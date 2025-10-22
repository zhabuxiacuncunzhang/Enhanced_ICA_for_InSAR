from osgeo import gdal
import numpy as np
from datetime import datetime
import argparse
import os

def valid_date(s):
    try:
        return datetime.strptime(s, "%Y%m%d")
    except ValueError:
        msg = "not a valid date: {0!r}".format(s)
        raise argparse.ArgumentTypeError(msg)
    
# Function to calculate the number of days between two dates
def calculate_days(start_date, end_date):
    # start_date = datetime.strptime(str(start_date), '%Y%m%d')
    # end_date = datetime.strptime(str(end_date), '%Y%m%d')
    return (end_date - start_date).days

def calculate_velocity(tif_file, days, result_file):

    print(f'Number of days: {days}')
    
    src = gdal.Open(tif_file)
    band = src.GetRasterBand(1)
    projection = src.GetProjection()
    transform = src.GetGeoTransform()
    data = band.ReadAsArray().astype(np.float32)
    velocity = data / ( days / 365.25 )
    driver = gdal.GetDriverByName('GTiff')
    out_raster = driver.Create(result_file, src.RasterXSize, src.RasterYSize, 1, gdal.GDT_Float32)
    out_raster.SetGeoTransform(transform)
    out_raster.SetProjection(projection)
    out_band = out_raster.GetRasterBand(1)
    out_band.WriteArray(velocity)
    out_band.FlushCache()
    out_band = None
    out_raster = None
    src = None
    

def main():
    parser = argparse.ArgumentParser(description='Calculate velocity from a GeoTIFF file for ISG method.')
    parser.add_argument("-t", dest='tif_file', metavar="tif file path and name", required=True, type=str, help='Path to the input GeoTIFF file')
    parser.add_argument("-s", dest='start_date', metavar="start date (YYYYMMDD)", type=valid_date, required=True, help='Start date of the date range')
    parser.add_argument("-e", dest='end_date', metavar="end date (YYYYMMDD)", type=valid_date, required=True, help='End date of the date range')
    parser.add_argument("-o", dest='result_file', metavar="result file path and name", required=True, type=str, help='Path to the output GeoTIFF file')
    
    args = parser.parse_args()
    
    try:
        if not os.path.isfile(args.tif_file):
            raise FileNotFoundError(f"TIF file not found: {args.tif_file}")
        if args.end_date <= args.start_date:
            raise ValueError("End date must be greater than start date.")
        days = calculate_days(args.start_date, args.end_date)
        calculate_velocity(args.tif_file, days, args.result_file)
    except Exception as e:
        print(f"An error occurred: {e}")

if __name__ == '__main__':
    main()