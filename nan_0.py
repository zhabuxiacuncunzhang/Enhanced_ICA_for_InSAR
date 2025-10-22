import numpy as np
import sys

file=sys.argv[1]

with open(file, 'rb') as f:
    data = np.fromfile(f, dtype=np.float32)

data=np.nan_to_num(data)
data.tofile(file)
