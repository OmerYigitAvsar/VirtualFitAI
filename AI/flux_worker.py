"""FLUX.2 klein worker. Runs inside ComfyUI's own Python and talks to its parent only through pipes."""

import json
import os
import struct
import sys
from io import BytesIO

MODEL = "flux-2-klein-4b-fp8.safetensors"
TEXT_ENCODER = "qwen_3_4b_fp8_mixed.safetensors"
VAE = "flux2-vae.safetensors"


def read(stream):
    size = stream.read(4)
    if len(size) < 4:
        return None
    header = json.loads(stream.read(struct.unpack(">I", size)[0]))
    return header, [stream.read(length) for length in header.pop("blobs")]


def write(stream, header, *blobs):
    data = json.dumps({**header, "blobs": [len(blob) for blob in blobs]}).encode()
    stream.write(struct.pack(">I", len(data)) + data + b"".join(blobs))
    stream.flush()


def main():
    # Libraries print freely, so the reply pipe is kept away from the normal output.
    replies = os.fdopen(os.dup(1), "wb")
    os.dup2(2, 1)
    requests = sys.stdin.buffer
    sys.argv = sys.argv[:1]

    import numpy as np
    import torch
    from PIL import Image

    import comfy.utils
    import nodes
    from comfy_extras.nodes_custom_sampler import BasicGuider, KSamplerSelect, RandomNoise, SamplerCustomAdvanced
    from comfy_extras.nodes_edit_model import ReferenceLatent
    from comfy_extras.nodes_flux import EmptyFlux2LatentImage, Flux2Scheduler

    comfy.utils.PROGRESS_BAR_ENABLED = False
    with torch.inference_mode():
        model = nodes.UNETLoader().load_unet(MODEL, "default")[0]
        clip = nodes.CLIPLoader().load_clip(TEXT_ENCODER, "flux2")[0]
        vae = nodes.VAELoader().load_vae(VAE)[0]
        write(replies, {
            "torch": torch.__version__, "rocm": torch.version.hip,
            "gpu": torch.cuda.is_available(),
            "device_name": torch.cuda.get_device_name(0) if torch.cuda.is_available() else "CPU",
        })
        while (message := read(requests)) is not None:
            job, blobs = message
            try:
                conditioning = nodes.CLIPTextEncode().encode(clip, job["prompt"])[0]
                for blob in blobs:
                    pixels = np.asarray(Image.open(BytesIO(blob)).convert("RGB"), dtype=np.float32) / 255
                    latent = nodes.VAEEncode().encode(vae, torch.from_numpy(pixels)[None])[0]
                    conditioning = ReferenceLatent.execute(conditioning, latent)[0]
                size = job["width"], job["height"]
                samples = SamplerCustomAdvanced.execute(
                    RandomNoise.execute(job["seed"])[0], BasicGuider.execute(model, conditioning)[0],
                    KSamplerSelect.execute("euler")[0], Flux2Scheduler.execute(job["steps"], *size)[0],
                    EmptyFlux2LatentImage.execute(*size)[0],
                )[0]
                image = nodes.VAEDecode().decode(vae, samples)[0][0]
                with BytesIO() as stream:
                    Image.fromarray((image.clamp(0, 1).float().cpu().numpy() * 255).round().astype(np.uint8)).save(stream, "PNG", compress_level=1)
                    write(replies, {}, stream.getvalue())
            except Exception as error:
                write(replies, {"error": f"{type(error).__name__}: {error}"})


if __name__ == "__main__":
    main()
