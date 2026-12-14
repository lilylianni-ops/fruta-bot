"""Comprobacion barata (CPU, CLIP ViT-B/32 ~600 MB) de que el objeto/accion pedido aparece en la imagen.
Prueba 'zero-shot': compara 'un personaje de fruta sosteniendo X' contra alternativas (manos vacias, sin personaje).
Es una guia aproximada, no una garantia: sirve para reintentar UNA vez con otra semilla."""
_m = None


def available():
    try:
        import torch, transformers  # noqa: F401
        return True
    except Exception:
        return False


def _load():
    global _m
    if _m is None:
        from transformers import CLIPModel, CLIPProcessor
        _m = (CLIPModel.from_pretrained("openai/clip-vit-base-patch32").eval(), CLIPProcessor.from_pretrained("openai/clip-vit-base-patch32"))
    return _m


def score(image_path, props, action=""):
    """Devuelve la probabilidad media (0-1) de que se vea cada objeto/accion; ~0.33 = azar. None si no hay CLIP."""
    if not available() or not (props or action):
        return None
    import torch
    from PIL import Image
    model, proc = _load()
    img = Image.open(image_path).convert("RGB")
    targets = [f"a fruit character holding {p}" for p in props] + ([f"a fruit character {action}"] if action else [])
    probs = []
    for t in targets:
        texts = [t, "a fruit character with empty hands", "a fruit character standing", "a landscape without characters"]
        with torch.no_grad():
            inp = proc(text=texts, images=img, return_tensors="pt", padding=True)
            p = model(**inp).logits_per_image.softmax(-1)[0, 0].item()
        probs.append(p)
    return sum(probs) / len(probs)


def unload():
    global _m
    _m = None
    import gc
    gc.collect()


def human_prob(image_path):
    """Probabilidad (CLIP) de que la imagen muestre una persona real en vez de una fruta con cara."""
    if not available():
        return 0.0
    import torch
    from PIL import Image
    model, proc = _load()
    texts = ["a photo of a real human person", "a fruit character with a face and tiny arms and legs", "a photo of a fruit"]
    with torch.no_grad():
        inp = proc(text=texts, images=Image.open(image_path).convert("RGB"), return_tensors="pt", padding=True)
        return model(**inp).logits_per_image.softmax(-1)[0, 0].item()
