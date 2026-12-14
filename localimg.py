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


def generate(prompt, negative, out_png, seed=0, w=512, h=896, steps=4, guidance=1.6, tries=4):
    """Genera una imagen. El filtro de seguridad de SD descarta resultados NSFW y se reintenta con otra semilla."""
    import torch
    pipe = _load()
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
