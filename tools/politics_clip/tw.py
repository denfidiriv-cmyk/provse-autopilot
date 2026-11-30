import sys,glob,wave,numpy as np,sherpa_onnx
d=glob.glob('/home/claude/provse-autopilot/tools/asr/sherpa-onnx-nemo-*')[0]
r=sherpa_onnx.OfflineRecognizer.from_transducer(encoder=f"{d}/encoder.int8.onnx",decoder=f"{d}/decoder.int8.onnx",joiner=f"{d}/joiner.int8.onnx",tokens=f"{d}/tokens.txt",model_type="nemo_transducer",num_threads=8)
w=wave.open(sys.argv[1]);a=np.frombuffer(w.readframes(w.getnframes()),dtype=np.int16).astype(np.float32)/32768
st=float(sys.argv[2]);en=float(sys.argv[3])
s=r.create_stream();s.accept_waveform(16000,a[int(st*16000):int(en*16000)]);r.decode_stream(s)
words=[];cur='';t0=None
for tok,t in zip(s.result.tokens,s.result.timestamps):
    if tok.startswith(' ') or tok.startswith('▁'):
        if cur: words.append((cur,t0))
        cur=tok.strip(' ▁');t0=t
    else: cur+=tok
if cur: words.append((cur,t0))
line=[]
for wd,t in words: line.append(f"{st+t:.1f}:{wd}")
print(' '.join(line))
