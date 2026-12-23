"""Güneşhale Rahibi: replay one stage or rebuild a preview in a separate scratch folder."""
import argparse, os, shutil, subprocess, sys, json, struct
from pathlib import Path

here = Path(__file__).resolve().parent
cli = argparse.ArgumentParser()
cli.add_argument("stage", choices=["sd", "mesh", "model", "texture", "replay"])
cli.add_argument("folder", type=Path)
args = cli.parse_args()
out = args.folder.resolve()
if out == here or here in out.parents:
    cli.error("Use a separate scratch folder")
out.mkdir(parents=True, exist_ok=True)
env = os.environ.copy()
co = Path(env.setdefault("BTE_COMFY_ROOT", str(Path.home()/"AppData/Local/Comfy-Desktop")))
home = Path(env.setdefault("BTE_COMFY_HOME", str(co/"ComfyUI-Installs/purpleLightPixelArt/ComfyUI")))
blender = env.get("BTE_BLENDER", r"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe")
I = env.setdefault("BTE_SD_I", "0")
env.update(HF_HUB_OFFLINE="1", PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1", TORCH_HOME=str(out))

def run(name, cmd, inputs, outputs):
    for f in inputs:
        if not (out/f).is_file():
            cli.error("Missing input: "+str(out/f))
    if any((out/f).exists() for f in outputs):
        cli.error("Existing output for "+name+". Use a fresh folder.")
    script = out/(name+".py")
    if script.exists() and script.read_bytes() != (here/script.name).read_bytes():
        cli.error("Different script in scratch folder: "+script.name)
    if not script.exists():
        shutil.copyfile(here/script.name, script)
    log = out/(name+"-"+args.stage+".log")
    with log.open("wb") as stream:
        proc = subprocess.run(cmd, cwd=out, env=env, stdout=stream, stderr=subprocess.STDOUT)
    if proc.returncode or not all((out/f).is_file() and (out/f).stat().st_size for f in outputs):
        raise SystemExit("Failed: "+str(log))
    print("OK", name, *outputs, flush=True)

def blend(name, inputs, outputs):
    run(name, [blender, "-b", "--factory-startup", "--python-exit-code", "1", "-P", name+".py"], inputs, outputs)

if args.stage in ("sd", "mesh"):
    sd = args.stage=="sd"
    run("pilot", [home/".venv/Scripts/python.exe", "-u", "pilot.py", "sd" if sd else "mesh"+I],
        [] if sd else ["archivist%s.png"%I], ["archivist%s.png"%I if sd else "archivist.obj"])
if args.stage in ("model", "replay"):
    volumes = ["vol%d.npz"%i for i in range(1)]
    run("volume", [sys.executable, "volume.py"], ["archivist.obj"], volumes)
    blend("forge", volumes, ["archivist_first.blend", "archivist_first.glb"])
if args.stage in ("texture", "replay"):
    blend("obsidian", ["archivist_first.blend"], ["uvarchivist.npy", "archivist_uv.blend"])
    maps = ["Rock.npy", "Magma.npy", "Polish.npy"]
    run("lava", [sys.executable, "lava.py"], ["uvarchivist.npy"], maps)
    blend("packarchivist", maps+["archivist_uv.blend"], ["Arsivci.blend", "porcelain_archivist.glb"])
    raw = (out/"porcelain_archivist.glb").read_bytes()
    doc = json.loads(raw[20:20+struct.unpack_from("<I",raw,12)[0]])
    for field, needed in [("nodes",{"ArmL","ArmR","Torso"}),("materials",{"Obsidian","Ember","Talons"})]:
        if not needed.issubset({i.get("name") for i in doc[field]}):
            raise SystemExit("Invalid GLB "+field)
    if len(doc["images"])<3:
        raise SystemExit("Missing textures")
    print("GLB OK", out)
