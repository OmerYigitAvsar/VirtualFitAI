from hashlib import file_digest
from pathlib import Path
from shutil import copyfile

from AI.engine import ROOT, WEIGHTS, configure_cache

FILES = (
    ("fashn-ai/fashn-vton-1.5", "model.safetensors", WEIGHTS,
     "d6cd38286885bc29fa487ea9383f80ffeb95862e7747c630d42c5d3c05bdd35a"),
    ("fashn-ai/DWPose", "yolox_l.onnx", WEIGHTS / "dwpose",
     "7860ae79de6c89a3c1eb72ae9a2756c0ccfbe04b7791bb5880afabd97855a411"),
    ("fashn-ai/DWPose", "dw-ll_ucoco_384.onnx", WEIGHTS / "dwpose",
     "724f4ff2439ed61afb86fb8a1951ec39c6220682803b4a8bd4f598cd913b1843"),
)


def digest(path: Path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def main():
    configure_cache()
    from huggingface_hub import hf_hub_download

    for repo, name, directory, expected in FILES:
        directory.mkdir(parents=True, exist_ok=True)
        path = directory / name
        if not path.exists() and name == "model.safetensors":
            original = ROOT.parent / name
            if original.is_file():
                if digest(original) != expected:
                    raise RuntimeError("Proje kökündeki model dosyasının SHA-256 değeri eşleşmiyor.")
                try:
                    path.hardlink_to(original)
                except OSError:
                    staged = path.with_suffix(".part")
                    copyfile(original, staged)
                    staged.replace(path)
        if path.exists() and digest(path) != expected:
            raise RuntimeError(f"{path} doğrulanamadı. Dosyayı inceleyip yeniden çalıştırın.")
        if not path.exists():
            cached = Path(hf_hub_download(repo, name))
            if digest(cached) != expected:
                raise RuntimeError(f"{name} resmi SHA-256 değeriyle eşleşmiyor.")
            staged = path.with_suffix(".part")
            copyfile(cached, staged)
            staged.replace(path)
        print(f"Doğrulandı {name} {expected}", flush=True)

    from fashn_human_parser import FashnHumanParser

    FashnHumanParser(device="cpu")
    print("FASHN Human Parser ağırlıkları yüklendi.", flush=True)


if __name__ == "__main__":
    main()
