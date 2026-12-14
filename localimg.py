"""Generador de imágenes LOCAL, gratis y sin claves (CPU): Stable Diffusion 1.5 fotorrealista + LCM-LoRA (4 pasos).
Modelos de Hugging Face con licencia CreativeML OpenRAIL-M (uso comercial permitido). Se descargan una vez (~2.3 GB) y
en Actions se cachean con actions/cache (~/.cache/huggingface). Sin cuotas ni créditos: corre en el propio runner."""
import os, time
from pathlib import Path

CKPT_REPO, CKPT_FILE = "SG161222/Realistic_Vision_V5.1_noVAE", "Realistic_Vision_V5.1_fp16-no-ema.safetensors"
VAE_REPO = "stabilityai/sd-vae-ft-mse"
LCM_REPO = "latent-consistency/lcm-lora-sdv1-5"
_pipe = None


def available():
    try:
        import torch, diffusers  # noqa: F401
        return True
    except Exception:
        return False


def _load():
    global _pipe
    if _pipe is not None:
        return _pipe
    import torch
    from diffusers import StableDiffusionPipeline, LCMScheduler, AutoencoderKL
    from huggingface_hub import hf_hub_download
    torch.set_num_threads(os.cpu_count() or 4)
    t = time.time()
    f = hf_hub_download(CKPT_REPO, CKPT_FILE)
    from diffusers.pipelines.stable_diffusion.safety_checker import StableDiffusionSafetyChecker
    from transformers import CLIPImageProcessor
    sc = StableDiffusionSafetyChecker.from_pretrained("CompVis/stable-diffusion-safety-checker")
    fe = CLIPImageProcessor.from_pretrained("openai/clip-vit-base-patch32")
    pipe = StableDiffusionPipeline.from_single_file(f, torch_dtype=torch.float32, safety_checker=sc, feature_extractor=fe,
                                                    config="stable-diffusion-v1-5/stable-diffusion-v1-5")
    pipe.vae = AutoencoderKL.from_pretrained(VAE_REPO, torch_dtype=torch.float32)
    pipe.load_lora_weights(LCM_REPO)
    pipe.fuse_lora()
    pipe.scheduler = LCMScheduler.from_config(pipe.scheduler.config)
    pipe.set_progress_bar_config(disable=True)
    print(f"[localimg] modelo listo en {time.time() - t:.0f}s", flush=True)
    _pipe = pipe
    return pipe


def generate(prompt, negative, out_png, seed=0, w=512, h=896, steps=4, guidance=1.6, tries=4, check=True):
    """Genera una imagen. El filtro de seguridad de SD descarta resultados NSFW y se reintenta con otra semilla."""
    import torch
    pipe = _load()
    sc_saved = pipe.safety_checker
    if not check:        # fondos de paisaje (sin personas): el filtro da falsos positivos (imagen negra) y gasta minutos del runner
        pipe.safety_checker = None
    try:
        return _generate(pipe, prompt, negative, out_png, seed, w, h, steps, guidance, tries)
    finally:
        pipe.safety_checker = sc_saved


def _generate(pipe, prompt, negative, out_png, seed, w, h, steps, guidance, tries):
    import torch
    # compel: permite prompts de mas de 77 tokens (si no, CLIP corta el final de la escena)
    from compel import Compel
    comp = Compel(tokenizer=pipe.tokenizer, text_encoder=pipe.text_encoder, truncate_long_prompts=False)
    pe, ne = comp([prompt, negative])[0:1], comp([prompt, negative])[1:2]
    pe, ne = comp.pad_conditioning_tensors_to_same_length([pe, ne])
    for k in range(tries):
        g = torch.Generator("cpu").manual_seed(int(seed) + 1000 * k)
        res = pipe(prompt_embeds=pe, negative_prompt_embeds=ne, width=w, height=h, num_inference_steps=steps,
                   guidance_scale=guidance, generator=g)
        flags = getattr(res, "nsfw_content_detected", None)
        if flags and flags[0]:
            print(f"[localimg] imagen descartada por el filtro de seguridad (intento {k + 1})", flush=True)
            continue
        res.images[0].save(out_png)
        return "local-sd"
    raise RuntimeError("el filtro de seguridad descarto todas las variantes")


def generate_checked(prompt, negative, out_png, seed=0, props=None, action="", threshold=0.40, **kw):
    kw.setdefault('steps', 6)
    kw.setdefault('guidance', 2.4)
    """Genera y comprueba con CLIP que el objeto/accion pedido se vea; si no, reintenta UNA vez con otra semilla
    y se queda con la mejor. Devuelve (nombre, puntaje|None)."""
    how = generate(prompt, negative, out_png, seed=seed, **kw)
    try:  # si CLIP ve una persona en vez de una fruta, vuelve a generar (hasta 2 veces, otra semilla)
        import propcheck, os
        best = propcheck.human_prob(out_png)
        k = 0
        while best > 0.5 and k < 1:
            k += 1
            alt0 = str(out_png) + ".h.png"
            generate(prompt, negative, alt0, seed=int(seed) + 101 * k, **kw)
            hp = propcheck.human_prob(alt0)
            print(f"[humancheck] persona={best:.2f} -> reintento {k}: {hp:.2f}", flush=True)
            if hp < best:
                os.replace(alt0, out_png); best = hp
            else:
                os.remove(alt0)
    except Exception as ex:
        print("[humancheck] omitido:", str(ex)[:100], flush=True)
    props = props or []
    if not (props or action):
        return how, None
    try:
        import propcheck
        s1 = propcheck.score(out_png, props, action)
        if s1 is None or s1 >= threshold:
            return how, s1
        alt = str(out_png) + ".alt.png"
        generate(prompt, negative, alt, seed=int(seed) + 7777, **kw)
        s2 = propcheck.score(alt, props, action)
        import os
        if s2 is not None and s2 > s1:
            os.replace(alt, out_png)
            print(f"[propcheck] reintento mejoro {s1:.2f} -> {s2:.2f}", flush=True)
            return how, s2
        os.remove(alt)
        print(f"[propcheck] el reintento no mejoro ({s1:.2f} vs {s2 if s2 is None else round(s2, 2)})", flush=True)
        return how, s1
    except Exception as ex:
        print("[propcheck] omitido:", str(ex)[:120], flush=True)
        return how, None


def unload():
    """Libera la memoria (~7 GB) entre etapas."""
    global _pipe
    _pipe = None
    try:
        import propcheck
        propcheck.unload()
    except Exception:
        pass
    import gc
    gc.collect()
