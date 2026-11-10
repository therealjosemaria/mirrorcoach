#!/usr/bin/env bash
set -euo pipefail
task_root="$HOME/.cache/mirrorpt/reuse-assessment-20261110"
pinned_sha="d5bbcd1f31dba754f716a26c3a4784502a6b9ede"
mkdir -p "$task_root"
if [ ! -d "$task_root/llama.cpp/.git" ]; then
  git clone --depth 1 https://github.com/ggml-org/llama.cpp.git "$task_root/llama.cpp"
fi
test "$(git -C "$task_root/llama.cpp" rev-parse HEAD)" = "$pinned_sha"
cmake -S "$task_root/llama.cpp" -B "$task_root/build" \
  -DCMAKE_BUILD_TYPE=Release -DLLAMA_CURL=OFF -DLLAMA_OPENSSL=OFF \
  -DLLAMA_BUILD_TESTS=OFF -DLLAMA_BUILD_SERVER=OFF -DLLAMA_BUILD_WEBUI=OFF \
  -DGGML_NATIVE=ON > "$task_root/build.log" 2>&1
cmake --build "$task_root/build" --target llama-mtmd-cli --parallel 2 >> "$task_root/build.log" 2>&1
"$task_root/build/bin/llama-mtmd-cli" --help > "$task_root/CLI_HELP.txt" 2>&1
python3 - "$task_root" <<'PY'
import hashlib,json,sys,time,urllib.request
from pathlib import Path
root=Path(sys.argv[1]); models=root/'models';models.mkdir(exist_ok=True)
repo='ggml-org/SmolVLM2-500M-Video-Instruct-GGUF'
base='https://huggingface.co/'+repo
with urllib.request.urlopen('https://huggingface.co/api/models/'+repo+'/tree/main',timeout=30) as response:
    tree=json.load(response)
needed=['SmolVLM2-500M-Video-Instruct-Q8_0.gguf','mmproj-SmolVLM2-500M-Video-Instruct-Q8_0.gguf']
rows=[]
for name in needed:
    info=next(row for row in tree if row['path']==name)
    expected=info['lfs']['oid']; size=info['size']
    assert size<1024**3
    path=models/name
    if not path.exists():
        request=urllib.request.Request(base+'/resolve/main/'+name,headers={'User-Agent':'MirrorPT-local-assessment/1.0'})
        deadline=time.monotonic()+600; total=0
        with urllib.request.urlopen(request,timeout=60) as response, path.with_suffix('.part').open('wb') as output:
            while block:=response.read(1024**2):
                total+=len(block)
                if total>size or time.monotonic()>deadline:raise RuntimeError('Declared download size/time exceeded')
                output.write(block)
        assert total==size
        path.with_suffix('.part').rename(path)
    actual=hashlib.sha256(path.read_bytes()).hexdigest()
    assert actual==expected,(name,'author-published LFS SHA mismatch')
    rows.append(dict(file=name,bytes=size,sha256=actual,author_lfs_sha256=expected,verified=True))
(root/'MODEL_MANIFEST.json').write_text(json.dumps(dict(repo=repo,files=rows),indent=2)+'\n')
print(json.dumps(dict(runtime='llama.cpp',weights=repo,ready=True,files=rows)))
PY
