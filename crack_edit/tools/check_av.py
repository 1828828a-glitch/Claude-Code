"""書き出したMP4の検査。黒や白の閃光の位置で絵を、波形の相互相関で音を、元データと突き合わせる"""
import sys,subprocess,numpy as np,cv2,soundfile as sf
mp4,wav,pat,n,fps=sys.argv[1],sys.argv[2],sys.argv[3],int(sys.argv[4]),30
r=subprocess.run(["ffmpeg","-v","error","-i",mp4,"-vf","scale=64:36","-f","rawvideo","-pix_fmt","gray","-"],capture_output=True).stdout; v=np.frombuffer(r,np.uint8).reshape(-1,36*64).astype(float)
s=np.stack([cv2.resize(cv2.cvtColor(cv2.imread(pat%f),6),(64,36),interpolation=cv2.INTER_AREA).ravel() for f in range(0,n,7)]).astype(float)
print("frames",len(v),"mean |diff| at same index",round(np.abs(v[0:n:7]-s).mean(),2),"at +1",round(np.abs(v[1:n:7][:len(s)-1]-s[:len(v[1:n:7][:len(s)-1])]).mean(),2))
a=subprocess.run(["ffmpeg","-v","error","-i",mp4,"-ac","1","-ar","48000","-f","f32le","-"],capture_output=True).stdout; a=np.frombuffer(a,np.float32); x,_=sf.read(wav); x=x.mean(1) if x.ndim>1 else x
L=48000*8; i=min(len(a),len(x))//2; p=np.fft.irfft(np.fft.rfft(a[i:i+L],2*L)*np.conj(np.fft.rfft(x[i:i+L],2*L))); k=int(p.argmax()); k=k-2*L if k>L else k; print("audio offset samples",k,"=",round(k/48,2),"ms; peak",round(float(np.abs(a).max()),3))
