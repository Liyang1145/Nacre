"""Nacre • local orchestral workstation."""
import os
from pathlib import Path

# One core per BLAS vector multiply avoids excessive LSTM thread overhead.
for name in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS'):
    os.environ[name]='1'
ROOT=Path(__file__).resolve().parents[1]
LIB=ROOT/'library'
CACHE=ROOT/'_work'
PROJECTS=ROOT/'projects'
EXPORTS=ROOT/'exports'
MEDIA=ROOT/'media'
for path in (CACHE,PROJECTS,EXPORTS,MEDIA):
    path.mkdir(exist_ok=True)
VERSION='0.9.0'
RATE=48000

