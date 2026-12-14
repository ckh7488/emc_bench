"""Build locally. Arguments: PlatformIO packages directory, TinyUSB 0.18.0 root, output directory."""
from pathlib import Path
from subprocess import run
import sys

packages, tinyusb, out = [Path(p).resolve() for p in sys.argv[1:]]
out.mkdir(exist_ok=True, parents=True)
src = Path(__file__).parent.resolve()
bin_dir = packages / "toolchain-gccarmnoneeabi/bin"
cmsis = packages / "framework-stm32cubef0/Drivers/CMSIS"
device = cmsis / "Device/ST/STM32F0xx"
usb = tinyusb / "src"
parts = [src.parent / "amp.c", src / "main.c", src / "usb.c",
         device / "Source/Templates/system_stm32f0xx.c",
         device / "Source/Templates/gcc/startup_stm32f072xb.s"]
parts.extend(usb / f for f in ["tusb.c", "common/tusb_fifo.c", "device/usbd.c",
             "device/usbd_control.c", "class/cdc/cdc_device.c", "portable/st/stm32_fsdev/dcd_stm32_fsdev.c"])
includes = [src, src.parent, device / "Include", cmsis / "Include", usb]
flags = ["-mcpu=cortex-m0", "-mthumb", "-DSTM32F072xB", "-std=gnu11", "-Os",
         "-ffunction-sections", "-fdata-sections", "-Wall", "-Wextra",
         "--specs=nano.specs", "--specs=nosys.specs", "-Wl,--gc-sections,-Map=amp.map"]
run([bin_dir / "arm-none-eabi-gcc", *flags, *["-I"+str(p) for p in includes],
     "-T", src / "app.ld", *parts, "-o", "amp.elf"], cwd=out, check=True)
run([bin_dir / "arm-none-eabi-size", "amp.elf"], cwd=out, check=True)
run([bin_dir / "arm-none-eabi-objcopy", "-O", "binary", "amp.elf", "amp.bin"], cwd=out, check=True)
blob = (out / "amp.bin").read_bytes()
assert int.from_bytes(blob[:4], "little") == 0x20004000
reset = int.from_bytes(blob[4:8], "little")
assert 0x08000000 <= reset < 0x08000000 + len(blob) and reset & 1

