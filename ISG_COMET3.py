import os, argparse, math
import numpy as np
from osgeo import gdal
from sklearn.decomposition import PCA, FastICA
from skimage.feature import graycomatrix, graycoprops
import matplotlib.pyplot as plt
from datetime import datetime
from matplotlib import cm
import matplotlib.colors as colors

def read_tif(unw_folder, file_list):
    images = []
    geotransforms = []
    projections = []
    with open(file_list, 'r') as f:
        files = [line.strip() for line in f]
    
    for file in files:
        dataset = gdal.Open(os.path.join(unw_folder, file ))
        if dataset is None:
            print(f"Failed to open file {file}")
            continue
        
        band = dataset.GetRasterBand(1)
        image = band.ReadAsArray()
        image[np.isnan(image)] = 0
        images.append(image.flatten())

        geotransforms.append(dataset.GetGeoTransform())
        projections.append(dataset.GetProjection())
    
    if not images:
        raise ValueError("No valid images found.")
    
    width = band.XSize
    length = band.YSize
    return np.array(images).T, width, length, geotransforms, projections

def to255(array, length, width):
    ymax = 255
    ymin = 0
    xmax = np.max(array)
    xmin = np.min(array)
    
    if xmax == xmin:
        return np.zeros((length, width), dtype=np.uint8)
    
    scaled_array = ((array - xmin) / (xmax - xmin) * (ymax - ymin) + ymin).astype(np.uint8)
    return scaled_array

def normalize_array(arr, epsilon=1e-10):
    arr = np.array(arr)
    min_val = np.min(arr)
    max_val = np.max(arr)
    if min_val == max_val:
        return np.full_like(arr, epsilon)
    else:
        return (arr - min_val) / (max_val - min_val) * (1 - 2 * epsilon) + epsilon

def top_n_indices(arr, n):
    arr = np.array(arr)
    indices = np.argsort(arr)[::-1][:n]
    return indices

def peak_index(A_, times):
    peak_indices = []
    for i in range(A_.shape[1]):
        AImageLine = A_[:, i]
        mean = np.mean(AImageLine)
        std = np.std(AImageLine)
        threshold1 = mean + times * std
        threshold2 = mean - times * std
        peak_ = np.where((AImageLine > threshold1) | (AImageLine < threshold2))[0]
        if len(peak_) > 0:
            peak_indices.append(int(i))
    return np.array(peak_indices)
    
def generate_simple_image_viewer(filename, start_index, end_index, image_folder, 
                                 image_prefix,  image_extension, peakAIndex, topGLCMIndex, GLCM):
    """
    生成一个简单的图片查看网页，图片从上到下顺序排列
    
    参数:
    image_prefix: 图片前缀
    start_index: 起始编号
    end_index: 结束编号
    image_folder: 图片文件夹名称
    image_extension: 图片扩展名
    """
    
    # 生成图片列表
    images = [f"{image_prefix}{i}{image_extension}" for i in range(start_index, end_index + 1)]
    
    html_content = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>IC iamges</title>
    <style>
        body {{
            font-family: Arial, sans-serif;
            max-width: 1600px;
            margin: 0 auto;
            padding: 20px;
            background-color: #f5f5f5;
        }}
        
        h1 {{
            text-align: center;
            color: #333;
            margin-bottom: 30px;
        }}
        
        .image-container {{
            background: white;
            padding: 20px;
            border-radius: 10px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        }}
        
        .image-item {{
            margin-bottom: 30px;
            text-align: center;
            border-bottom: 1px solid #eee;
            padding-bottom: 20px;
        }}
        
        .image-item:last-child {{
            border-bottom: none;
        }}
        
        .image-name {{
            font-weight: bold;
            margin-bottom: 10px;
            color: #666;
            font-size: 16px;
        }}
        
        .image-content {{
            max-width: 100%;
            height: auto;
            border-radius: 5px;
            box-shadow: 0 2px 8px rgba(0,0,0,0.1);
            margin-top: 15px; 
        }}
        
        .image-counter {{
            text-align: center;
            margin-top: 20px;
            color: #888;
            font-size: 14px;
        }}

        .selected-label {{
            color: #ff6b6b;
            font-weight: bold;
            background-color: #fff5f5;
            padding: 2px 6px;
            border-radius: 4px;
            border: 2px solid #ff6b6b;
        }}

        .peak-label {{
            color: #4ecdc4;
            font-weight: bold;
            background-color: #f0fffe;
            padding: 2px 6px;
            border-radius: 4px;
            border: 2px solid #4ecdc4;
        }}

        .GLCM-label {{
            color: #1a535c;
            font-weight: bold;
        }}
    </style>
</head>
<body>
    <h1>IC_{start_index} - IC_{end_index}</h1>
    
    <div class="image-container">
"""

    # 为每张图片添加HTML
    for i, image in enumerate(images):
        html_content += f"""
        <div class="image-item">
            <div class="image-name">{image_prefix}{start_index + i}</div>
        <div>"""
        html_content += f"""<span class='GLCM-label'>GLCM: {GLCM[start_index + i]:.4f}</span>  """
        if int(start_index + i) in topGLCMIndex:
            html_content += f"<span class='selected-label'>(Selected by GLCM)</span>  "
        if (start_index + i) in peakAIndex:
            html_content += f"<span class='peak-label'>(Selected by Peak A)</span> "
        html_content += f"""
            </div>
            <img class="image-content" src="{image_folder}/{image}" alt="{image_prefix}{start_index + i}">
        </div>
        """

    # 在循环结束后添加计数器和结束标签
    html_content += f"""
        <div class="image-counter">
            共 {len(images)} 张图片
        </div>
    </body>
    </html>
    """
    
    # 写入HTML文件
    
    with open(filename, "w", encoding="utf-8") as f:
        f.write(html_content)
    
    # print(f"已生成简单图片查看器: {filename}")
    # print(f"图片数量: {len(images)} 张")
    # print(f"图片路径: {image_folder}/")
    # print(f"请确保图片文件存在于 {image_folder} 文件夹中")


def ISG(unw_folder, file_list, sumOfRatio=0.85, ICAOfPCA=2, peakAtimes=3):

    running_date = datetime.today().strftime("%Y%m%dT%H%M%S")
    result_folder = os.path.join(os.path.abspath(os.path.join(unw_folder, "..")), 'ICA_result_' + running_date)
    log_file = result_folder + '/ICA_' + running_date +'.log'

    print(log_file)
    print(f"result folder: {result_folder}")

    if not os.path.exists(unw_folder):
        print(f"unw folder {unw_folder} is not found")
        exit()
    else:
        if not os.path.exists(result_folder):   
            os.makedirs(result_folder)
        else:
            print(f"results would be overwritten")
    logfile = open(log_file, 'w')
    if not os.path.exists(file_list):
        print(f"please enter correct file list")
        exit()

    if ICAOfPCA < 0:
        print(f"please enter correct ICAOfPCA")
        exit()
    if peakAtimes < 0:
        print(f"please enter correct peakAtimes")
        exit()

    with open(file_list, 'r') as f:
        files = [line.strip() for line in f]

    for file in files:
        file = os.path.join(unw_folder, file )
        if not os.path.exists(file):
            print(f"{file} is not found")
            exit()
        # else:
        #     print(f"{file} is found")

    
    phsStack, width, length, geotransforms, projections = read_tif(unw_folder, file_list)

    print(f"phsStack shape: {phsStack.shape}")
    print(f"width: {width}, length: {length}")

    phsMean = np.true_divide(phsStack.sum(axis=0), (phsStack != 0).sum(axis=0))  # 计算每列上不等于0的值的和除以个数
    phsSubMeanStack = np.where(phsStack != 0, phsStack - phsMean, 0)  # 不在0的位置上减去平均值

    # print(phsStack.sum(axis=1))
    zero_rows = np.where(phsStack.sum(axis=1) == 0.0)
    #print(f"Indices of columns with all elements as zero: {zero_rows}")

    pca = PCA()
    pca.fit(phsStack)
    ratio=pca.explained_variance_ratio_

    sum=0
    for i in range(len(ratio)):
        sum+=ratio[i]
        if(sum>sumOfRatio):
            print("Number of selected ICs:", i)
            print("Accumulated SVD value:", sum)
            print("Number of selected ICs:", i, file=logfile)
            print("Accumulated SVD value:", sum, file=logfile)
            break

    numOfPCA=i

    if ICAOfPCA != 0:
        numOfICA = math.ceil(numOfPCA * ICAOfPCA)
        if numOfICA > phsStack.shape[1]:
            numOfICA = phsStack.shape[1]
    else:
        numOfICA = phsStack.shape[1]
    print("Number of ICA:", numOfICA)
    print("Number of ICA:", numOfICA, file=logfile)

    ica = FastICA(numOfICA, whiten='unit-variance')
    S_ = ica.fit_transform(phsSubMeanStack)  # Reconstruct signals
    A_ = ica.mixing_  # Get estimated mixing matrix
    S_ = S_.astype('float32')
    A_ = A_.astype('float32')

    np.savez(result_folder + '/ICA.npz', S_, A_)

    print("S shape:", S_.shape)
    print("A shape:", A_.shape)

    numOfS=S_.shape[1]

    contrast=np.empty(numOfS)
    dissimilarity=np.empty(numOfS)
    energy=np.empty(numOfS)
    correlation=np.empty(numOfS)
    homogeneity=np.empty(numOfS)

    S_nan = np.copy(S_)
    for idx in zero_rows[0]:
        S_nan[idx, :] = np.nan

    # for i in range(S_nan.shape[1]):
    #     SImageLine = S_nan[:, i]
    #     SImage=SImageLine.reshape([length,width])
    #     result_name = os.path.join(result_folder, f'SImage_{i}.png')
    #     if os.path.exists(result_name):
    #         os.remove(result_name)
    #     plt.imshow(SImage, cmap='jet')
    #     plt.title(f'SImage {i}')
    #     plt.colorbar()
    #     plt.savefig(result_name, format='png')
    #     plt.close()

    for i in range(S_.shape[1]):
        SImageLine=S_[:,i]
        SImage=SImageLine.reshape([length,width])
        gray_image=to255(SImage,length,width)

        d = [5]  # 距离
        angles = [0, np.pi/4, np.pi/2, 3*np.pi/4]  # 角度

        # 计算GLCM
        glcm = graycomatrix(gray_image, distances=d, angles=angles, levels=256, symmetric=True, normed=True)

        # 计算GLCM特征
        contrast[i] = np.mean(graycoprops(glcm, 'contrast'))
        dissimilarity[i] = np.mean(graycoprops(glcm, 'dissimilarity'))
        energy[i] = np.mean(graycoprops(glcm, 'energy'))
        correlation[i] = np.mean(graycoprops(glcm, 'correlation'))
        homogeneity[i] = np.mean(graycoprops(glcm, 'homogeneity'))

        print(f"GLCM {i}", file=logfile)
        # 输出特征值
        print("Contrast:", contrast[i], file=logfile)
        print("Dissimilarity:", dissimilarity[i], file=logfile)
        print("Energy:", energy[i], file=logfile)
        print("Correlation:", correlation[i], file=logfile)
        print("Homogeneity:", homogeneity[i], file=logfile)

    contrastNor=normalize_array(contrast)
    dissimilarityNor=normalize_array(dissimilarity)
    one_contrastNor=1-contrastNor
    one_dissimilarityNor=1-dissimilarityNor

    GLCM=one_contrastNor*one_dissimilarityNor*energy*correlation
    for i in range(len(GLCM)):
        print(f"GLCM {i}: {GLCM[i]}", file=logfile)
    # numOfPCA = 6
    topGLCMIndex0=top_n_indices(GLCM, numOfPCA)
    print("index of selected ICs with GLCM:", topGLCMIndex0)
    print("index of selected ICs with GLCM:", topGLCMIndex0, file=logfile)
    if peakAtimes != 0:
        peakAIndex = peak_index(A_, peakAtimes) 
    else:
        peakAIndex = []   
    print("index of selected ICs with peak in peakA:", peakAIndex)
    print("index of selected ICs with peak in peakA:", peakAIndex, file=logfile)
    topGLCMIndex = np.unique(np.append(topGLCMIndex0, peakAIndex)).astype(int)

    print("index of all selected ICs:", topGLCMIndex)
    print("index of all selected ICs:", topGLCMIndex, file=logfile)

    newS = S_[:,topGLCMIndex]
    newA = A_[:,topGLCMIndex]

    for i in range(S_.shape[1]):
        ICImage = S_[:, i].reshape([length, width])
        ICImage_name = os.path.join(result_folder, f'IC_{i}.tif')
        driver = gdal.GetDriverByName('GTiff')
        out_tif = driver.Create(ICImage_name, width, length, 1, gdal.GDT_Float32)
        out_tif.SetGeoTransform(geotransforms[0])
        out_tif.SetProjection(projections[0])
        out_band = out_tif.GetRasterBand(1)
        out_band.WriteArray(ICImage)
        out_band.FlushCache()
        out_tif = None

        # Plot ICImage
        # 设置字体
        plt.rcParams['font.family'] = 'Arial'
        plt.rcParams['font.size'] = 6
        plt.rcParams['font.weight'] = 'normal'
        plt.rcParams['axes.labelweight'] = 'bold'
        plt.rcParams['axes.titleweight'] = 'bold'

        # 创建图形，设置宽度比例让时间序列图更窄
        fig = plt.figure(figsize=(12, 3))
        
        # 创建子图布局：左边是TIFF，右边是时间序列
        gs = fig.add_gridspec(1, 2, width_ratios=[0.2, 0.2])
        ax_tif = fig.add_subplot(gs[0])
        ax_ts = fig.add_subplot(gs[1])

        vmin = np.percentile(ICImage, 5)
        vmax = np.percentile(ICImage, 95)
        vcenter = 0
        cmap = cm.coolwarm
        norm = colors.TwoSlopeNorm(vmin=vmin*10, vcenter=0, vmax=vmax*10)

        # 计算经纬度
        x0, dx, dxdy, y0, dydx, dy = geotransforms[0]
        lon = np.linspace(x0, x0+dx*width, width)  
        lat = np.linspace(y0, y0+dy*length, length) 
        # 绘制TIFF图像
        pc = ax_tif.imshow(ICImage, norm=norm, cmap=cmap, 
                        extent=[lon.min(), lon.max(), lat.min(), lat.max()])

        # 添加坐标轴标签和标题
        ax_tif.set_xlabel('Longitude')
        ax_tif.set_ylabel('Latitude')
        tif_name = ICImage_name.replace('.tif', '')
        ax_tif.set_title(f'IC_{i}', fontsize=6, fontweight='bold')

        # 添加colorbar
        cbar = fig.colorbar(pc, ax=ax_tif, shrink=0.6, extend='both')

        dates = [one.split('.')[0] for one in files]
        values = A_[:, i]
        # 绘制时间序列
        ax_ts.plot(range(len(dates)), values, 'o-', linewidth=0.5, markersize=2, 
                  color='blue', markerfacecolor='red', markeredgecolor='darkred')
        
        # 在每个数据点右边显示数值
        for ii, (x, y) in enumerate(zip(range(len(dates)), values)):
            ax_ts.annotate(f'{y:.2f}', 
                          xy=(x, y), 
                          xytext=(2, 0),  # 向右偏移
                          textcoords='offset points',
                          ha='left', va='center',
                          fontsize=3,
                          bbox=dict(boxstyle="round,pad=0.3", facecolor="yellow", alpha=0.7))
        
        # 设置时间序列图的属性
        ax_ts.set_title(f'IC_{i} Time Series', fontsize=6, fontweight='bold')
        ax_ts.set_ylabel('A Value', fontweight='bold')
        ax_ts.set_xlabel('Time Index', fontweight='bold')
        ax_ts.grid(True, alpha=0.3)
        ax_ts.set_xticks(range(len(dates)))
        ax_ts.set_xticklabels(dates, rotation=45, ha='right')

        # 调整布局
        plt.tight_layout()
        # 保存图像
        plt.savefig(f"{tif_name}.png", dpi=300, bbox_inches='tight')
        plt.savefig(f"{tif_name}.pdf", dpi=300, bbox_inches='tight')
        
        plt.close(fig)  # 关闭图形以释放内存

    # Generate simple image viewer for all IC images
    generate_simple_image_viewer(os.path.join(result_folder, f'IC.html'), 0, S_.shape[1]-1, './', 
                                 image_prefix="IC_", image_extension=".png", 
                                 peakAIndex=peakAIndex, topGLCMIndex=topGLCMIndex0, GLCM=GLCM)

    # save A
    list_files = np.array(files).reshape(-1, 1)
    col_value = np.hstack((list_files, A_.astype('str')))
    col_name = ",".join([f"IC{i}" for i in range(A_.shape[1])])
    col_name = "date," + col_name
    np.savetxt(os.path.join(result_folder, f'ICA_A.csv'), col_value, header=col_name, 
               delimiter=",", fmt='%s', comments='' ) 


    # Plot newA
    result_name = os.path.join(result_folder, 'A.png')
    plt.figure()
    for i in range(newA.shape[1]):
        plt.plot(newA[:, i], label=f'IC{topGLCMIndex[i]}')
    plt.grid(True)
    if os.path.exists(result_name):
        os.remove(result_name)
    plt.xlabel('Date')
    xticks = np.arange(0, len(files), max(1, len(files) // 10))
    if xticks[-1] != len(files) - 1:
        xticks = np.append(xticks, len(files) - 1)
    plt.xticks(ticks=xticks, 
               labels=[datetime.strptime(files[i][9:17], "%Y%m%d").strftime("%Y-%m-%d") for i in xticks], 
               rotation=45)
    plt.ylabel('Value')
    plt.legend()
    plt.savefig(result_name, format='png', bbox_inches='tight')
    plt.close()

    newPhsStackMean = np.dot(newS, newA.T)
    newPhsStack = newPhsStackMean + ica.mean_.astype('float32')
    newPhsStack = newPhsStack + phsMean
    # print(f"newPhsStack shape: {newPhsStack.shape}")

    # Set the positions in newPhsStack to 0 where phsStack has 0
    newPhsStack[phsStack == 0] = np.nan

    for newPhs in range(newPhsStack.shape[1]):
        result_name = os.path.join(result_folder, f'{files[newPhs]}.ICA.tif')
        driver = gdal.GetDriverByName('GTiff')
        out_tif = driver.Create(result_name, width, length, 1, gdal.GDT_Float32)
        out_tif.SetGeoTransform(geotransforms[0])
        out_tif.SetProjection(projections[0])
        out_band = out_tif.GetRasterBand(1)
        out_band.WriteArray(newPhsStack[:, newPhs].reshape(length, width))
        out_band.FlushCache()
        out_tif = None

    logfile.close()

if __name__ == "__main__":

    parser = argparse.ArgumentParser(description="ISG (ICA+SVD+GLCM) on unwrapped interferogram images.")

    parser.add_argument("-i", dest="unw_folder", metavar='unw folder', type=str, required=True, 
                        help="Path to the folder containing the .geo.unw.tif files.")
    parser.add_argument("-l", dest="file_list", metavar='file list', type=str, required=True, 
                        help="Path to the file containing the list of GeoTIFF files.")
    parser.add_argument("-r", dest="sumOfRatio", metavar='sum of ratio', type=float, default=0.85, 
                        help="Sum of explained variance ratio for PCA (default: 0.85).")
    parser.add_argument("-q", dest="ICAOfPCA", metavar='ICA / PCA', type=float, default=2, 
                        help="ratio of ICA to PCA components (default: 2).")
    parser.add_argument("-t", dest="peakAtimes", metavar='peak A times', type=float, default=3, 
                        help="Threshold for peak detection in A (default: 3).")

    args = parser.parse_args()

    ISG(args.unw_folder, args.file_list, sumOfRatio=args.sumOfRatio
        , ICAOfPCA=args.ICAOfPCA, peakAtimes=args.peakAtimes)
