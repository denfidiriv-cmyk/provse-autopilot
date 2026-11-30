import sys,glob,wave,numpy as np,sherpa_onnx
d=glob.glob('/home/claude/provse-autopilot/tools/asr/sherpa-onnx-nemo-*')[0]
r=sherpa_onnx.OfflineRecognizer.from_transducer(encoder=f"{d}/encoder.int8.onnx",decoder=f"{d}/decoder.int8.onnx",joiner=f"{d}/joiner.int8.onnx",tokens=f"{d}/tokens.txt",model_type="nemo_transducer",num_threads=8)
w=wave.open(sys.argv[1]);a=np.frombuffer(w.readframes(w.getnframes()),dtype=np.int16).astype(np.float32)/32768
W=20*16000
for i in range(0,len(a),W):
    s=r.create_stream();s.accept_waveform(16000,a[i:i+W]);r.decode_stream(s)
    print(f"{i//16000//60:02d}:{i//16000%60:02d} {s.result.text}",flush=True)
