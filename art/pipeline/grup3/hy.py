# hy.py <klasör> <ad>: klasör/<ad>.png -> klasör/<ad>.obj (Hunyuan3D-2 şekil, doku yok). Grup 3 (Aslan, Boğa).
import sys,os
from pathlib import Path
root=Path(sys.argv[1]).resolve(); nm=sys.argv[2]
co=Path(os.environ['BTE_COMFY_ROOT'])
home=Path(os.environ['BTE_COMFY_HOME'])
sys.path.insert(0,str(home))
sys.argv=['main.py','--disable-all-custom-nodes','--lowvram','--base-directory',str(root)]
import comfy.options
comfy.options.enable_args_parsing()
import nodes,torch,folder_paths
models=co/'ComfyUI-Shared/models/checkpoints'
with torch.inference_mode():
    import comfy.sd
    from comfy_extras.nodes_hunyuan3d import EmptyLatentHunyuan3Dv2,Hunyuan3Dv2Conditioning,VAEDecodeHunyuan3D,VoxelToMesh
    model,_,vae,vision=comfy.sd.load_checkpoint_guess_config(str(models/'hunyuan3d-dit-v2_fp16.safetensors'),output_vae=True,output_clip=False,output_clipvision=True)[:4]
    folder_paths.set_input_directory(str(root)); image=nodes.LoadImage().load_image(nm+'.png')[0]
    vision_out=nodes.CLIPVisionEncode().encode(vision,image,'none')[0]
    p,n=Hunyuan3Dv2Conditioning.execute(vision_out).result
    latent=EmptyLatentHunyuan3Dv2.execute(2048,1).result[0]
    x=nodes.common_ksampler(model,1344,24,5.5,'euler','simple',p,n,latent)[0]
    vox=VAEDecodeHunyuan3D.execute(vae,x,4800,192).result[0]
    obj=VoxelToMesh.execute(vox,'surface net',.6).result[0]
    vs=obj.vertices[0].cpu().tolist(); fs=obj.faces[0].cpu().tolist()
    with open(root/(nm+'.obj'),'w') as f:
        for v in vs:f.write('v %f %f %f\n'%tuple(v))
        for t in fs:f.write('f %d %d %d\n'%tuple(i+1 for i in t))
    print('mesh',nm,len(vs),len(fs))
