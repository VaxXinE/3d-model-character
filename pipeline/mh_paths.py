"""Lokasi file pipeline. MPFB_DATA = folder src/mpfb/data dari repo makehumancommunity/mpfb2 (aset CC0)."""
import os
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA=os.path.join(os.environ.get('MPFB_DATA',os.path.join(ROOT,'mpfb2','src','mpfb','data')),'')
WORK=os.path.join(ROOT,'build');os.makedirs(WORK,exist_ok=True)
GLB=os.path.join(ROOT,'arya-web.glb')
w=lambda n:os.path.join(WORK,n)
