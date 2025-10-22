import numpy as np
import sys,os

if len(sys.argv) < 2:
    print("Save ICA A mertix from *.npz to csv")
    print("Writtren by Xuesong Zhang")
    print("usage:")
    print("     python save_A.py ICA.npz")
    exit()


file = sys.argv[1]
data = np.load(file)
save_path = os.path.dirname(os.path.abspath(file))
A = data['arr_1']

col_name = 'IC0'

for i in range(A.shape[1]-1):
    col_name = col_name + ",IC" + str(i+1)
#print(col_name)

np.savetxt( save_path+"/ICA_A.csv", A, header=col_name, delimiter=",", fmt='%f', comments='' ) 
