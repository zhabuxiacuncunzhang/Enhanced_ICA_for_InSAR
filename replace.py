from osgeo import gdal
import numpy as np
import argparse

def replace_tif_values(small_tif_path, large_tif_path, output_tif_path):
    # Open the small tif file
    small_tif = gdal.Open(small_tif_path)
    small_band = small_tif.GetRasterBand(1)
    small_data = small_band.ReadAsArray()
    small_transform = small_tif.GetGeoTransform()

    # Open the large tif file
    large_tif = gdal.Open(large_tif_path, gdal.GA_Update)
    large_band = large_tif.GetRasterBand(1)
    large_data = large_band.ReadAsArray()
    large_transform = large_tif.GetGeoTransform()


    # Calculate the pixel offsets based on the geotransform
    x_offset = int((small_transform[0] - large_transform[0]) / large_transform[1])
    y_offset = int((small_transform[3] - large_transform[3]) / large_transform[5])

    # Calculate the end positions and clip if necessary
    x_end = min(x_offset + small_data.shape[1], large_data.shape[1])
    y_end = min(y_offset + small_data.shape[0], large_data.shape[0])

    # Calculate the corresponding end positions in the small tif
    small_x_end = x_end - x_offset
    small_y_end = y_end - y_offset

    # Replace the values in the large tif with the values from the small tif
    for i in range(small_y_end):
        for j in range(small_x_end):
            if not np.isnan(small_data[i, j]) and small_data[i, j] != 0:
                large_data[y_offset + i, x_offset + j] = small_data[i, j]

    # Write the modified data to the large tif file
    driver = gdal.GetDriverByName('GTiff')
    output_tif = driver.CreateCopy(output_tif_path, large_tif, 0)
    output_band = output_tif.GetRasterBand(1)
    output_band.WriteArray(large_data)
    output_tif.FlushCache()

    # Close the datasets
    small_tif = None
    large_tif = None
    output_tif = None

# main

def main():
    parser = argparse.ArgumentParser(description='Replace values in a large tif file with values from a small tif file')
    parser.add_argument('-s', dest='small_tif_path', metavar='small tif path', type=str, required=True, help='small tif path')
    parser.add_argument('-l', dest='large_tif_path', metavar='large tif path', type=str, required=True, help='large tif path')
    parser.add_argument('-o', dest='output_tif_path', metavar='output tif path', type=str, required=True, help='output tif path')
    args = parser.parse_args()

    replace_tif_values(args.small_tif_path, args.large_tif_path, args.output_tif_path)

if __name__ == "__main__":
    main()