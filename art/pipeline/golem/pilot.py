import sys,os
from pathlib import Path
root=Path(__file__).resolve().parent
mode=sys.argv[1]
I=int(os.environ.get('BTE_SD_I','0'))
co=Path(os.environ['BTE_COMFY_ROOT'])
home=Path(os.environ['BTE_COMFY_HOME'])
sys.path.insert(0,str(home))
sys.argv=['main.py','--disable-all-custom-nodes','--lowvram','--base-directory',str(root)]
import comfy.options
comfy.options.enable_args_parsing()
import nodes,torch,folder_paths
from PIL import Image
import numpy as np
models=co/'ComfyUI-Shared/models/checkpoints'
folder_paths.add_model_folder_path('checkpoints',str(models))
with torch.inference_mode():
 if mode=='sd':
    model,clip,vae=nodes.CheckpointLoaderSimple().load_checkpoint('sd_xl_base_1.0.safetensors')
    def cond(s):return nodes.CLIPTextEncode().encode(clip,s)[0]
    pos=cond('one single character only, full body sculpted miniature of a huge hulking stone golem with a bull head, massive body built from stacked mossy grey boulders, thick green moss on the shoulders and head, two big curved grey stone bull horns with a wreath of pink roses around the base of the horns, a large glowing emerald green crystal heart set in the middle of the chest, small glowing green eyes, enormous long arms ending in heavy boulder fists, short thick legs, arms hanging away from the body, stylized fantasy videogame enemy, hand painted 3d render, centered front view, entire figure isolated on solid light gray background, studio lighting')
    neg=cond('character sheet, turnaround, multiple views, several figures, weapon, shield, sword, axe, cape, wings, human face, cropped, closeup, cut off feet, base, pedestal, scenery, grass, text, watermark, side view, blur, dark, black')
    for i in [I]:
        latent=nodes.EmptyLatentImage().generate(768,1024,1)[0]
        x=nodes.common_ksampler(model,73411+i*13,22,6.0,'euler','normal',pos,neg,latent)[0]
        im=vae.decode(x['samples'])[0]
        Image.fromarray((im.cpu().numpy()*255).clip(0,255).astype('uint8')).save(root/f'golem{i}.png')
        print('DONE',i)
 if mode.startswith('mesh'):
    import comfy.sd
    from comfy_extras.nodes_hunyuan3d import EmptyLatentHunyuan3Dv2,Hunyuan3Dv2Conditioning,VAEDecodeHunyuan3D,VoxelToMesh
    model,_,vae,vision=comfy.sd.load_checkpoint_guess_config(str(models/'hunyuan3d-dit-v2_fp16.safetensors'),output_vae=True,output_clip=False,output_clipvision=True)[:4]
    folder_paths.set_input_directory(str(root)); image=nodes.LoadImage().load_image('golem'+mode[-1]+'.png')[0]
    vision_out=nodes.CLIPVisionEncode().encode(vision,image,'none')[0]
    p,n=Hunyuan3Dv2Conditioning.execute(vision_out).result
    latent=EmptyLatentHunyuan3Dv2.execute(2048,1).result[0]
    x=nodes.common_ksampler(model,1344,22,5.5,'euler','simple',p,n,latent)[0]
    vox=VAEDecodeHunyuan3D.execute(vae,x,4800,144).result[0]
    obj=VoxelToMesh.execute(vox,'surface net',.6).result[0]
    vs=obj.vertices[0].cpu().tolist()
    fs=obj.faces[0].cpu().tolist()
    with open(root/'golem.obj','w') as f:
        for v in vs:f.write('v %f %f %f\n'%tuple(v))
        for t in fs:f.write('f %d %d %d\n'%tuple(i+1 for i in t))
    print('mesh',len(vs),len(fs))
