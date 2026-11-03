"""No-model numerical check for Qwen patch inversion; uses existing NumPy env."""
import json
from types import SimpleNamespace

import numpy as np

from scripts.training.run_repaired_task import verify_pixels


def main():
    results=[]
    for count in (4,6,8):
        frames=np.random.default_rng(42+count).integers(0,256,size=(count,192,384,3),dtype=np.uint8)
        p=SimpleNamespace(patch_size=16,merge_size=2,temporal_patch_size=2,do_rescale=True,
                          rescale_factor=1/255,do_normalize=True,image_mean=[.5]*3,image_std=[.5]*3)
        normalized=((frames.transpose(0,3,1,2).astype(np.float32)/255)-.5)/.5
        patches=normalized.reshape(1,count//2,2,3,6,2,16,12,2,16).transpose(0,1,4,7,5,8,3,2,6,9).reshape(-1,1536)
        error=verify_pixels(patches,frames,p,[[count//2,12,24]],np)
        try: verify_pixels(patches,frames[::-1],p,[[count//2,12,24]],np)
        except AssertionError: rejected=True
        else: raise AssertionError('Distinct reversed frames were not rejected')
        results.append(dict(frames=count,pixel_inverse_max_error=error,reversed_frames_rejected=rejected))
    print(json.dumps(dict(model_calls=0,checks=results),indent=2))


if __name__=='__main__': main()
