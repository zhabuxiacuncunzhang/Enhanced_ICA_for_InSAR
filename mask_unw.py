import os
import numpy as np
from osgeo import gdal, ogr
from shapely.geometry import Polygon, Point
import argparse

def read_mask_coordinates(mask_file):
    with open(mask_file, 'r') as f:
        lines = f.readlines()
    coordinates = [tuple(map(float, line.strip().split())) for line in lines]
    return coordinates

def apply_mask(tif_path, mask_coords, output_path, keep):
    if os.path.exists(output_path):
        print(f"Output file {output_path} already exists. Skipping...")
        return
    # 打开 TIFF 文件
    tif_ds = gdal.Open(tif_path, gdal.GA_ReadOnly)
    if not tif_ds:
        raise FileNotFoundError(f"Failed to open TIFF file: {tif_path}")

    # 获取 TIFF 文件的地理信息
    geo_transform = tif_ds.GetGeoTransform()
    proj = tif_ds.GetProjection()
    x_min = geo_transform[0]
    y_max = geo_transform[3]
    pixel_width = geo_transform[1]
    pixel_height = geo_transform[5]

    # 创建掩膜数组
    mask = np.zeros((tif_ds.RasterYSize, tif_ds.RasterXSize), dtype=np.uint8)

    # 创建掩膜区域的多边形
    mask_polygon = Polygon(mask_coords)

    # 获取掩膜的像素坐标
    for x in range(tif_ds.RasterXSize):
        for y in range(tif_ds.RasterYSize):
            x_geo = x_min + x * pixel_width
            y_geo = y_max + y * pixel_height
            if mask_polygon.contains(Point(x_geo, y_geo)):
                mask[y, x] = 1

    # 读取原始影像数据
    band = tif_ds.GetRasterBand(1)
    data = band.ReadAsArray()

    # 应用掩膜
    if keep == True:
        masked_data = np.where(mask == 1, data, 0)
    else:
        masked_data = np.where(mask == 1, 0, data)

    # 创建输出掩膜 TIFF 文件
    driver = gdal.GetDriverByName('GTiff')
    out_ds = driver.Create(output_path, tif_ds.RasterXSize, tif_ds.RasterYSize, 1, gdal.GDT_Float32)
    out_ds.SetGeoTransform(geo_transform)
    out_ds.SetProjection(proj)
    out_ds.GetRasterBand(1).WriteArray(masked_data)
    out_ds.FlushCache()

    print(f"Masked TIFF saved to {output_path}")

def main():
    parser = argparse.ArgumentParser(description='Apply a mask to a unw file.')
    parser.add_argument("-m", dest='mask_file', metavar='mask file', type=str, required=True, help='Path to the mask file (include an end-to-end list of lon, lat)')
    parser.add_argument("-i", dest='tif_path', metavar='tif path', type=str, required=True, help='Path to the input TIFF directory')
    parser.add_argument("-o", dest='out_path', metavar='output path', type=str, required=True, help='Path to the output TIFF directory')
    parser.add_argument('--keep', dest='keep', action='store_true', default=False, help='Whether to keep the masked area')

    args = parser.parse_args()

    mask_coords = read_mask_coordinates(args.mask_file)

    if not os.path.exists(args.out_path):
        os.makedirs(args.out_path)

    for file_name in os.listdir(args.tif_path):
        if file_name.endswith(".tif"):
            input_tif = os.path.join(args.tif_path, file_name)
            output_tif = os.path.join(args.out_path, f"masked_{file_name}")
            apply_mask(input_tif, mask_coords, output_tif, args.keep)

if __name__ == '__main__':
    main()
