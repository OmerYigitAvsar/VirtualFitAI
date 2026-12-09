import argparse

import torch
import torchvision
from AI.engine import torch_device


def main():
    parser = argparse.ArgumentParser(description="PyTorch üzerinde gerçek tensör çarpımı.")
    parser.add_argument("--cpu", action="store_true")
    args = parser.parse_args()
    print(f"PyTorch {torch.__version__}, torchvision {torchvision.__version__}, HIP {torch.version.hip}, CUDA {torch.version.cuda}")
    if not args.cpu and (not torch.version.hip or not torch.cuda.is_available()):
        raise SystemExit("ROCm ile erişilebilen AMD GPU yok.")
    device = torch.device("cpu") if args.cpu else torch_device()
    if not args.cpu and device.type != "cuda":
        raise SystemExit("AMD GPU testi için VIRTUALFIT_DEVICE seçeneğini kontrol edin.")
    if device.type == "cuda":
        torch.cuda.set_device(device)
    a = torch.tensor([[0., 1.], [2., 3.]], device=device)
    assert (a @ a).cpu().tolist() == [[2., 3.], [6., 11.]]
    name = "CPU" if args.cpu else torch.cuda.get_device_name(device)
    print(f"Tensör çarpımı doğrulandı ({name}).")


if __name__ == "__main__":
    main()
