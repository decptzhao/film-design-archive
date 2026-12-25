"""Headless Mesa EGL/GLES3 shader, mesh, texture and camera check. No browser claims."""
import ctypes as C, json, base64, io, re, sys, math
from pathlib import Path
import numpy as np
from PIL import Image
P=Path(__file__).resolve().parent
E=C.CDLL('libEGL.so.1');G=C.CDLL('libGLESv2.so.2')
I=C.c_int;U=C.c_uint;F=C.c_float;V=C.c_void_p;S=C.c_char_p
def func(lib,n,r,*a):
 f=getattr(lib,n);f.restype=r;f.argtypes=a;return f
ed=func(E,'eglGetPlatformDisplay',V,U,V,V)(0x31DD,None,None)
a=I();b=I();assert func(E,'eglInitialize',U,V,V,V)(ed,C.byref(a),C.byref(b))
assert func(E,'eglBindAPI',U,U)(0x30A0)
attrib=(I*15)(0x3033,1,0x3040,0x40,0x3024,8,0x3023,8,0x3022,8,0x3021,8,0x3025,24,0x3038)
cfg=V();n=I();assert func(E,'eglChooseConfig',U,V,V,V,I,V)(ed,attrib,C.byref(cfg),1,C.byref(n)) and n.value
w,h=1440,1100
sa=(I*5)(0x3057,w,0x3056,h,0x3038)
surface=func(E,'eglCreatePbufferSurface',V,V,V,V)(ed,cfg,sa)
ctx=func(E,'eglCreateContext',V,V,V,V,V)(ed,cfg,None,(I*3)(0x3098,3,0x3038))
assert ctx and surface and func(E,'eglMakeCurrent',U,V,V,V,V)(ed,surface,surface,ctx)
def gl(n,r,*a):return func(G,'gl'+n,r,*a)
print(gl('GetString',S,U)(0x1F02).decode(),gl('GetString',S,U)(0x1F01).decode())
src=Path(sys.argv[1]).read_text()
payload=json.loads(re.search(r'const data=(\{.*?\});',src,re.S).group(1))
vs=re.search(r'const VS=`(.*?)`;',src,re.S).group(1)
fs=re.search(r'const FS=`(.*?)`;',src,re.S).group(1)
program=gl('CreateProgram',U)()
for code,t in [(vs,0x8B31),(fs,0x8B30)]:
 shader=gl('CreateShader',U,U)(t); ss=S(code.encode());gl('ShaderSource',None,U,I,V,V)(shader,1,C.byref(ss),None);gl('CompileShader',None,U)(shader);ok=I();gl('GetShaderiv',None,U,U,V)(shader,0x8B81,C.byref(ok))
 if not ok.value:
  buf=C.create_string_buffer(4096);gl('GetShaderInfoLog',None,U,I,V,V)(shader,4096,None,buf);raise RuntimeError(buf.value.decode())
 gl('AttachShader',None,U,U)(program,shader)
gl('LinkProgram',None,U)(program);ok=I();gl('GetProgramiv',None,U,U,V)(program,0x8B82,C.byref(ok));assert ok.value
gl('UseProgram',None,U)(program)
def loc(n):return gl('GetUniformLocation',I,U,S)(program,n.encode())
def gen(n):
 x=U();gl('Gen'+n,None,I,V)(1,C.byref(x));return x.value
def buffer(target,data):
 a=np.frombuffer(base64.b64decode(data),dtype=np.uint8);x=gen('Buffers');gl('BindBuffer',None,U,U)(target,x);gl('BufferData',None,U,C.c_size_t,V,U)(target,a.nbytes,a.ctypes.data,0x88E4);return a.nbytes
vao=gen('VertexArrays');gl('BindVertexArray',None,U)(vao);buffer(0x8892,payload['verts'])
for i,(size,offset) in enumerate(zip([3,3,2,1],[0,12,24,32])):
 gl('EnableVertexAttribArray',None,U)(i);gl('VertexAttribPointer',None,U,I,U,C.c_ubyte,I,V)(i,size,0x1406,0,36,offset)
count=buffer(0x8893,payload['indices'])//4
for j,(k,uniform) in enumerate([('atlas','atlas'),('diffuse','irradiance'),('specular','reflection')]):
 im=Image.open(io.BytesIO(base64.b64decode(payload[k]))).convert('RGBA');a=np.array(im)
 tex=gen('Textures');gl('ActiveTexture',None,U)(0x84C0+j);gl('BindTexture',None,U,U)(0x0DE1,tex)
 gl('TexImage2D',None,U,I,I,I,I,I,U,U,V)(0x0DE1,0,0x1908,im.width,im.height,0,0x1908,0x1401,a.ctypes.data)
 for k,val in [(0x2801,0x2703),(0x2800,0x2601),(0x2802,0x2901 if j else 0x812F),(0x2803,0x812F)]:gl('TexParameteri',None,U,U,I)(0x0DE1,k,val)
 gl('GenerateMipmap',None,U)(0x0DE1);gl('Uniform1i',None,I,I)(loc(uniform),j)
gl('Viewport',None,I,I,I,I)(0,0,w,h);gl('Enable',None,U)(0x0B71);gl('Enable',None,U)(0x0B44);gl('CullFace',None,U)(0x0405)
def unit(v):return v/np.linalg.norm(v)
def camera(yaw,pitch,zoom,focus):
 cam=np.array([math.sin(yaw)*math.cos(pitch),math.sin(pitch),math.cos(yaw)*math.cos(pitch)])
 rt=unit(np.cross([0,1,0],cam));up=np.cross(cam,rt);aspect=w/h;sy=zoom/math.tan(math.radians(15.7))*min(1,aspect);sx=sy/aspect
 near,far=30,800;A=(far+near)/(far-near);B=-2*far*near/(far-near);t=143+cam@focus
 vp=np.array([[rt[i]*sx,up[i]*sy,-A*cam[i],-cam[i]] for i in range(3)]+[[-rt@focus*sx,-up@focus*sy,A*t+B,t]],np.float32)
 ref=np.array([math.sin(.51)*math.cos(.455),math.sin(.455),math.cos(.51)*math.cos(.455)]);rr=unit(np.cross([0,1,0],ref));ru=np.cross(ref,rr);rot=np.ascontiguousarray((np.stack([rr,ru,ref],1)@np.stack([rt,up,cam],0)).T,dtype=np.float32)
 return cam*143+focus,vp,rot
def render(tag,y,p,z,focus=(0,0,0),clay=False):
 eye,vp,rot=camera(y,p,z,np.array(focus));gl('UniformMatrix4fv',None,I,I,C.c_ubyte,V)(loc('vp'),1,0,vp.ctypes.data)
 gl('UniformMatrix3fv',None,I,I,C.c_ubyte,V)(loc('lightRot'),1,0,rot.ctypes.data)
 v=eye.astype(np.float32);gl('Uniform3fv',None,I,I,V)(loc('eye'),1,v.ctypes.data);gl('Uniform1i',None,I,I)(loc('clay'),int(clay))
 gl('ClearColor',None,F,F,F,F)(0,0,0,0);gl('Clear',None,U)(0x4000|0x0100)
 gl('DrawElements',None,U,I,U,V)(0x0004,count,0x1405,None)
 a=np.empty((h,w,4),np.uint8);gl('ReadPixels',None,I,I,I,I,U,U,V)(0,0,w,h,0x1908,0x1401,a.ctypes.data)
 err=gl('GetError',U)();assert not err,hex(err)
 im=Image.fromarray(a[::-1]);bg=Image.new('RGBA',im.size,(172,173,169,255));bg.alpha_composite(im);bg=bg.convert('RGB');bg.resize((1008,770),Image.Resampling.LANCZOS).save(P/(prefix+'-'+tag+'.png'),compress_level=6 if tag=='hero' else 1)
views=[('hero',.51,.455,1,(0,0,0)),('rear',-2.38,.48,1.2,(0,0,0)),('rearclose',-2.32,.6,2.4,(-17,11,-11)),('front',0,0,1.3,(0,0,0)),('back',math.pi,0,1.3,(0,0,0)),('right',math.pi/2,0,1.3,(0,0,0)),('left',-math.pi/2,0,1.3,(0,0,0)),('top',0,1.56,1.3,(0,0,0)),('bottom',0,-1.56,1.3,(0,0,0)),('bottomtilt',.31,-1.30,1.6,(0,0,0)),('bottom-rot',1.50,-1.43,1.65,(0,0,0))]
orbit=[('orbit-%02d'%i,i*math.pi/6,.40,1.16,(0,0,0)) for i in range(12)]+[('pitch-%02d'%i,.61,-1.45+i*.29,1.25,(0,0,0)) for i in range(11)]
for prefix,group in [('view',views),('rotation',orbit)]:
 for tag,y,p,z,f in group:render(tag,y,p,z,f)
 print('Rendered',len(group),'views;',count//3,'triangles, shader GL errors zero')
