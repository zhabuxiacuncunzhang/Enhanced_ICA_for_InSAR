import numpy  as np
import os
import matplotlib.pyplot as plt
from datetime import datetime
from osgeo import gdal
import argparse



def read_tif(unw_folder, file_list):
    images = []
    geotransforms = []
    projections = []
    with open(file_list, 'r') as f:
        files = [line.strip() for line in f]
    
    for file in files:
        dataset = gdal.Open(os.path.join(unw_folder, file + ".geo.unw.tif"))
        if dataset is None:
            print(f"Failed to open file {file}")
            continue
        
        band = dataset.GetRasterBand(1)
        image = band.ReadAsArray()
        images.append(image.flatten())
        
        geotransforms.append(dataset.GetGeoTransform())
        projections.append(dataset.GetProjection())
    
    if not images:
        raise ValueError("No valid images found.")
    
    width = band.XSize
    length = band.YSize
    return np.array(images).T, width, length, geotransforms, projections

def valid_index(index):
    # index = str(index)
    try:
        indices = list(map(int, index.strip('[]').split()))
        return all(isinstance(i, int) for i in indices)
    except ValueError:
        return False

def ISG_manul(unw_folder, file_list, npz_file_path, index, result_folder):
    if not os.path.exists(unw_folder):
        print(f"unw folder {unw_folder} is not found")
        exit()
    else:
        if not os.path.exists(result_folder):   
            os.makedirs(result_folder)
        else:
            print(f"results would be overwritten")

    if not os.path.exists(file_list):
        print(f"please enter correct file list")
        exit()

    if not os.path.exists(npz_file_path):
        print(f"npz file {npz_file_path} is not found")
        exit()

    index = str(index)


    with open(file_list, 'r') as f:
        files = [line.strip() for line in f]

    for file in files:
        file = os.path.join(unw_folder, file + ".geo.unw.tif")
        if not os.path.exists(file):
            print(f"{file} is not found")
            exit()
        
    phsStack, width, length, geotransforms, projections = read_tif(unw_folder, file_list)

    print(f"phsStack shape: {phsStack.shape}")
    print(f"width: {width}, length: {length}")

    phsMean = np.true_divide(phsStack.sum(axis=0), (phsStack != 0).sum(axis=0))  # 计算每列上不等于0的值的和除以个数
    phsSubMeanStack = np.where(phsStack != 0, phsStack - phsMean, 0)  



    data = np.load(npz_file_path, mmap_mode='r')
    S = data['arr_0']
    A = data['arr_1']
    print("S shape:", S.shape)
    print("A shape:", A.shape)

    Index = list(map(int, index.strip('[]').split()))
    print("index:", Index)

    newS = S[:, Index]
    newA = A[:, Index]

    print("newS shape:", newS.shape)
    print("newA shape:", newA.shape)


    result_name = os.path.join(result_folder, 'A.png')
    plt.figure()
    for i in range(newA.shape[1]):
        plt.plot(newA[:, i], label=f'IC{Index[i]}')
    plt.grid(True)
    if os.path.exists(result_name):
        os.remove(result_name)
    plt.xlabel('Date')
    xticks = np.arange(0, len(files), max(1, len(files) // 10))
    if xticks[-1] != len(files) - 1:
        xticks = np.append(xticks, len(files) - 1)
    plt.xticks(ticks=xticks, 
                labels=[datetime.strptime(files[i][-8:], "%Y%m%d").strftime("%Y-%m-%d") for i in xticks], 
                rotation=45)
    plt.ylabel('Value')
    plt.legend()
    plt.savefig(result_name, format='png', bbox_inches='tight')
    plt.close()

    newPhsStackMean = np.dot(newS, newA.T)
    #newPhsStack = newPhsStackMean + ica.mean_.astype('float32')
    newPhsStack = newPhsStackMean
    newPhsStack = newPhsStack + phsMean
        # print(f"newPhsStack shape: {newPhsStack.shape}")

        # Set the positions in newPhsStack to 0 where phsStack has 0
    newPhsStack[phsStack == 0] = np.nan

    for newPhs in range(newPhsStack.shape[1]):
        result_name = os.path.join(result_folder, f'{files[newPhs]}.ICA_manu.tif')
        driver = gdal.GetDriverByName('GTiff')
        out_tif = driver.Create(result_name, width, length, 1, gdal.GDT_Float32)
        out_tif.SetGeoTransform(geotransforms[0])
        out_tif.SetProjection(projections[0])
        out_band = out_tif.GetRasterBand(1)
        out_band.WriteArray(newPhsStack[:, newPhs].reshape(length, width))
        out_band.FlushCache()
        out_tif = None


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="ISG Manual Processing")
    parser.add_argument('-u', dest="unw_folder", required=True, type=str, help="Path to the unw folder")
    parser.add_argument('-l', dest="file_list", required=True, type=str, help="Path to the file list")
    parser.add_argument('-z', dest="npz_file_path", required=True, type=str, help="Path to the npz file")
    parser.add_argument('-i', dest="index", required=True, type=str, help="Index list in \"[index index]\"")
    parser.add_argument('-o', dest="result_folder", required=True, type=str, help="Path to the result folder")
    
    args = parser.parse_args()

    ISG_manul(args.unw_folder, args.file_list, args.npz_file_path, args.index, args.result_folder)

