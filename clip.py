import os
import glob
import sys
import argparse
import re
from osgeo import gdal

def read_aoi(file_path):
    with open(file_path, 'r') as file:
        lines = file.readlines()
        coords = [list(map(float, line.strip().split())) for line in lines]
        min_lon = min(coord[0] for coord in coords)
        min_lat = min(coord[1] for coord in coords)
        max_lon = max(coord[0] for coord in coords)
        max_lat = max(coord[1] for coord in coords)
    return min_lon, min_lat, max_lon, max_lat

def check_files(tif_files):
    if not tif_files:
        print("No .tif files found.")
        return False

    for tif_file in tif_files:
        if os.path.getsize(tif_file) == 0:
            print(f"File {tif_file} is empty.")
            return False

    date_pattern = re.compile(r'(\d{8})_(\d{8})')
    dates = []
    for tif_file in tif_files:
        match = date_pattern.search(os.path.basename(tif_file))
        if match:
            dates.append(match.groups())
        else:
            print(f"File {tif_file} does not match the date pattern.")
            return False

    for i in range(len(dates) - 1):
        if dates[i][1] != dates[i + 1][0]:
            print(f"Dates in files are not consecutive: {dates[i][1]} != {dates[i + 1][0]}")
            return False

    return True

def check_aoi_within_tif(aoi_coords, tif_file):
    dataset = gdal.Open(tif_file)
    if not dataset:
        print(f"Unable to open {tif_file}")
        return False

    geotransform = dataset.GetGeoTransform()
    tif_min_lon = geotransform[0]
    tif_max_lon = tif_min_lon + geotransform[1] * dataset.RasterXSize
    tif_max_lat = geotransform[3]
    tif_min_lat = tif_max_lat + geotransform[5] * dataset.RasterYSize

    min_lon, min_lat, max_lon, max_lat = aoi_coords

    if min_lon < tif_min_lon or max_lon > tif_max_lon or min_lat < tif_min_lat or max_lat > tif_max_lat:
        print("AOI is out of the bounds of the first tif file.")
        return False

    return True

def clip_tif(input_folder, output_folder, min_lon, min_lat, max_lon, max_lat, if_check=True):
    if not os.path.exists(input_folder):
        print(f"Input folder {input_folder} does not exist.")
        return

    tif_files = glob.glob(os.path.join(input_folder, '*.tif'))
    tif_files.sort()
    # if if_check:
    #     if not check_files(tif_files):
    #         return

    if not check_aoi_within_tif((min_lon, min_lat, max_lon, max_lat), tif_files[0]):
        return

    if not os.path.exists(output_folder):
        os.makedirs(output_folder)

    for tif_file in tif_files:
        output_file = os.path.join(output_folder, os.path.basename(tif_file).replace('.tif', '_clip.tif'))
        if os.path.exists(output_file):
            print(f"Clipped file {output_file} already exists. Skipping...")
            continue
        print(f"Clipping {tif_file}...")
        gdal.Translate(output_file, tif_file, projWin=[min_lon, max_lat, max_lon, min_lat])

def main():
    parser = argparse.ArgumentParser(description="Clip .tif files to a specified bounding box")
    
    # add arguments
    parser.add_argument('-i', dest="input_folder", metavar="input folder", type=str, required=True, help="Path to the input folder containing .tif files")
    parser.add_argument('-o', dest="output_folder", metavar="output folder", type=str, required=True, help="Path to the output folder to save clipped .tif files")
    parser.add_argument('-a', dest="aoi_file", metavar="aoi file", type=str, required=True, help="Path to the AOI file containing bounding box coordinates")

    # parse arguments
    args = parser.parse_args()

    if args.input_folder is None or args.output_folder is None or args.aoi_file is None:
        parser.print_help()

    input_folder = args.input_folder
    output_folder = args.output_folder
    aoi_file = args.aoi_file

    min_lon, min_lat, max_lon, max_lat = read_aoi(aoi_file)
    print(f"Bounding box: {min_lon} {min_lat} {max_lon} {max_lat}")
    clip_tif(input_folder, output_folder, min_lon, min_lat, max_lon, max_lat)

if __name__ == "__main__":
    main()