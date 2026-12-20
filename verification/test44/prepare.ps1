$ErrorActionPreference='Stop'
$l=Get-Content source-lock.json -Raw | ConvertFrom-Json
git config --global core.autocrlf false
git init work/rulith
git -C work/rulith fetch --depth 1 $l.distribution.url $l.distribution.commit
if ($LASTEXITCODE -ne 0) {throw 'recipe fetch'}
git -C work/rulith checkout --detach FETCH_HEAD
if ($LASTEXITCODE -ne 0 -or (git -C work/rulith rev-parse HEAD) -ne $l.distribution.commit) {throw 'recipe drift'}
$blob=git -C work/rulith hash-object $l.distribution.manifest_path
if ($LASTEXITCODE -ne 0 -or $blob -ne $l.distribution.manifest_git_blob) {throw 'manifest drift'}
git init work/rulith/src/llama.cpp
git -C work/rulith/src/llama.cpp fetch --depth 1 $l.engine.url $l.engine.commit
if ($LASTEXITCODE -ne 0) {throw 'engine fetch'}
git -C work/rulith/src/llama.cpp checkout --detach FETCH_HEAD
if ($LASTEXITCODE -ne 0 -or (git -C work/rulith/src/llama.cpp rev-parse HEAD) -ne $l.engine.commit) {throw 'engine drift'}
$src='work/rulith/src/llama.cpp'
New-Item -ItemType Directory -Force work/input
git -C $src archive -o "$pwd/work/input/old.zip" HEAD
if ($LASTEXITCODE) {throw 'base archive'}
python research/test26_auto/stage.py --engine work/rulith/src/llama.cpp
if ($LASTEXITCODE) {throw 'source replay'}
python research/test26_auto/attest.py --engine $src --manifest work/base.json
if ($LASTEXITCODE) {throw 'source replay'}
python research/test28_auto/stage.py $src
if ($LASTEXITCODE) {throw 'source replay'}
python research/test26_auto/attest.py --engine $src --manifest work/source28.json
if ($LASTEXITCODE) {throw 'source replay'}
python research/test29_verify/stage.py $src
if ($LASTEXITCODE) {throw 'source replay'}
python research/test26_auto/attest.py --engine $src --manifest work/source29.json
if ($LASTEXITCODE) {throw 'source replay'}
python research/test30_rate/stage.py $src
if ($LASTEXITCODE) {throw 'source replay'}
python research/test26_auto/attest.py --engine $src --manifest work/source30.json
if ($LASTEXITCODE) {throw 'source replay'}
python research/test32_adaptive/stage.py $src
if ($LASTEXITCODE) {throw 'source replay'}
python research/test26_auto/attest.py --engine $src --manifest work/source32.json
if ($LASTEXITCODE) {throw 'source replay'}
python research/test33/stage.py $src work/source32.json
if ($LASTEXITCODE) {throw 'source replay'}
python research/test34/stage.py $src
if ($LASTEXITCODE) {throw 'source replay'}
python research/test35/stage.py $src
if ($LASTEXITCODE) {throw 'source replay'}
python research/test36/stage.py $src
if ($LASTEXITCODE) {throw 'source replay'}
python research/test37/stage.py $src
if ($LASTEXITCODE) {throw 'source replay'}
python research/test38/stage.py $src
if ($LASTEXITCODE) {throw 'source replay'}
python research/test39/stage.py $src
if ($LASTEXITCODE) {throw 'source replay'}
python research/test40/stage.py $src
if ($LASTEXITCODE) {throw 'source replay'}
python research/test41/stage.py $src
if ($LASTEXITCODE) {throw 'source replay'}
python research/test42/stage.py $src
if ($LASTEXITCODE) {throw 'source replay'}
python research/test43/stage.py $src
if ($LASTEXITCODE) {throw 'source replay'}
Rename-Item work/rulith previous
$ErrorActionPreference='Stop'
$l=Get-Content research/test44/source-lock.json -Raw | ConvertFrom-Json
git config --global core.autocrlf false
git init work/rulith
git -C work/rulith fetch --depth 1 $l.distribution.url $l.distribution.commit
if ($LASTEXITCODE -ne 0) {throw 'recipe fetch'}
git -C work/rulith checkout --detach FETCH_HEAD
if ($LASTEXITCODE -ne 0 -or (git -C work/rulith rev-parse HEAD) -ne $l.distribution.commit) {throw 'recipe drift'}
$blob=git -C work/rulith hash-object $l.distribution.manifest_path
if ($LASTEXITCODE -ne 0 -or $blob -ne $l.distribution.manifest_git_blob) {throw 'manifest drift'}
git init work/rulith/src/llama.cpp
git -C work/rulith/src/llama.cpp fetch --depth 1 $l.engine.url $l.engine.commit
if ($LASTEXITCODE -ne 0) {throw 'engine fetch'}
git -C work/rulith/src/llama.cpp checkout --detach FETCH_HEAD
if ($LASTEXITCODE -ne 0 -or (git -C work/rulith/src/llama.cpp rev-parse HEAD) -ne $l.engine.commit) {throw 'engine drift'}
Push-Location work/rulith
python bootstrap/bootstrap.py --verify
if ($LASTEXITCODE) {throw 'release mismatch'}
Pop-Location
python research/test44/stage.py work
if ($LASTEXITCODE) {throw 'candidate drift'}
python -X utf8 verification/test44/experts_merge.py work/rulith/src/llama.cpp
if ($LASTEXITCODE) {throw 'expert dispatch'}
