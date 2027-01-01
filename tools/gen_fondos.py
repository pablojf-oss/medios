#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Genera los 30 fondos al óleo con SDXL. Semillas fijas: la salida es reproducible."""
import os, sys, torch
from diffusers import StableDiffusionXLPipeline

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from carruseles_spec import CARRUSELES, OIL

OUT = sys.argv[1] if len(sys.argv) > 1 else "/sbx/home/bg"
os.makedirs(OUT, exist_ok=True)

NEG = ("text, letters, words, watermark, signature, logo, people, person, human, "
       "face, hands, crowd, photograph, photorealistic, 3d render, cgi, "
       "oversaturated, neon, cartoon, anime, blurry, lowres, frame, border")

pipe = StableDiffusionXLPipeline.from_pretrained(
    "stabilityai/stable-diffusion-xl-base-1.0",
    torch_dtype=torch.float16, variant="fp16", use_safetensors=True,
).to("cuda")
pipe.set_progress_bar_config(disable=True)

for car in CARRUSELES:
    for i, placa in enumerate(car["placas"], start=1):
        path = os.path.join(OUT, f"{car['slug']}_{i:02d}.png")
        if os.path.exists(path):
            print("skip", path, flush=True)
            continue
        prompt = placa["scene"] + ", " + OIL
        seed = abs(hash((car["slug"], i))) % (2**31)
        g = torch.Generator("cuda").manual_seed(seed)
        img = pipe(prompt=prompt, negative_prompt=NEG, width=768, height=960,
                   num_inference_steps=42, guidance_scale=6.8, generator=g).images[0]
        img.save(path)
        print("ok", path, "seed", seed, flush=True)
print("DONE", flush=True)
