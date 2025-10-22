from osgeo import gdal
import numpy as np
import argparse
import os

def read_tif_list(file_path):
    with open(file_path, 'r') as file:
        tif_list = [line.strip() for line in file]
    return tif_list

def sum_tif_files(tif_path, tif_list, suffix, output_path):
    # Open the first file to get metadatals
    first_tif = os.path.join(tif_path, tif_list[0]+suffix)
    if not os.path.isfile(first_tif):
        raise FileNotFoundError(f"TIFF file not found: {first_tif}")
    src = gdal.Open(first_tif)
    band = src.GetRasterBand(1)
    # data_sum = band.ReadAsArray().astype(np.float32)
    geotransform = src.GetGeoTransform()
    projection = src.GetProjection()
    xsize = src.RasterXSize
    ysize = src.RasterYSize

    data_sum = np.zeros((ysize, xsize), dtype=np.float32)
    # Sum the rest of the files
    for tif in tif_list:
        tif_input = os.path.join(tif_path, tif+suffix)
        if not os.path.isfile(tif_input):
            raise FileNotFoundError(f"TIFF file not found: {tif_input}")
        src = gdal.Open(tif_input)
        band = src.GetRasterBand(1)
        data_sum += band.ReadAsArray().astype(np.float32)

        tif_output = os.path.join(output_path, "culmap_"+tif_list[0][:8]+"_"+tif[-8:]+suffix)
        #print(tif_output)
        # Create the output file
        driver = gdal.GetDriverByName('GTiff')
        out_raster = driver.Create(tif_output, xsize, ysize, 1, gdal.GDT_Float32)
        out_raster.SetGeoTransform(geotransform)
        out_raster.SetProjection(projection)
        out_band = out_raster.GetRasterBand(1)
        out_band.WriteArray(data_sum)
        out_band.FlushCache()


def main():
    parser = argparse.ArgumentParser(description='Sum a list of TIFF files for ISG method.')
    parser.add_argument("-i", dest='tif_path', metavar="tif path", required=True, type=str, help='Path of TIFF files.')
    parser.add_argument("-l", dest='list_file', metavar="list_file path", required=True, type=str, help='List of TIFF files.')
    parser.add_argument("-s", dest='suffix', metavar="tif_file suffix", type=str, default=".ICA.tif", help='Suffix to files (Default: .ICA.tif).')
    parser.add_argument("-o", dest='output_path', metavar="output path", required=True, type=str, help='Path to the output TIFF file.')
    args = parser.parse_args()

    try:
        if not os.path.isdir(args.tif_path):
            raise NotADirectoryError(f"TIFF path not found: {args.tif_path}")
        if not os.path.isfile(args.list_file):
            raise FileNotFoundError(f"List file not found: {args.list_file}")
        if not os.path.isdir(args.output_path):
            raise NotADirectoryError(f"Output path not found: {args.output_path}")
    except (NotADirectoryError, FileNotFoundError) as e:
        print(e)
        return

    tif_list = read_tif_list(args.list_file)
    sum_tif_files(args.tif_path, tif_list, args.suffix, args.output_path)

if __name__ == '__main__':
    main()