import os
import shutil
import argparse
import re
from datetime import datetime

product_location = '/gws/nopw/j04/nceo_geohazards_vol1/public/LiCSAR_products/'

def valid_frame(s):
    pattern = r'^\d{3}[AD]_\d{5}_\d{6}$'  
    if not bool(re.fullmatch(pattern, s)): 
        raise argparse.ArgumentTypeError(f"please enter correct frame name")
    return s
    
def valid_date(s):
    try:
        return datetime.strptime(s, "%Y%m%d").strftime("%Y%m%d")
    except ValueError:
        raise argparse.ArgumentTypeError(f"Invalid date format: {s}. Expected format: YYYYMMDD")

def select_images_in_date_range(directory, start_date, end_date):
    selected_images = []
    start_date = datetime.strptime(start_date, '%Y%m%d')
    end_date = datetime.strptime(end_date, '%Y%m%d')

    for filename in os.listdir(directory):
        if '_' in filename:
            date_str1, date_str2 = filename.split('_')
            try:
                date1 = datetime.strptime(date_str1, '%Y%m%d')
                date2 = datetime.strptime(date_str2, '%Y%m%d')
                if start_date <= date1 <= end_date and start_date <= date2 <= end_date:
                    selected_images.append(filename)
            except ValueError:
                continue

    return selected_images

def perp_file(work_path, frame_name, start_date, end_date):
    ## create folder
    epochs_path = os.path.join(product_location,str(int(frame_name[:3])),frame_name,'interferograms')

    if not os.path.exists(work_path):
        os.mkdir(work_path)

    if not os.path.exists(epochs_path):
        print(f"please enter correct frame name")
        exit()

    proj_path = work_path
    interfero_path = os.path.join(proj_path, 'interferograms')
    cc_path = os.path.join(proj_path, 'cc')
    log_path = os.path.join(proj_path, 'log')
    metadata_path = os.path.join(proj_path, 'metadata')

    if not os.path.exists(proj_path):
        os.makedirs(proj_path)
    if not os.path.exists(interfero_path):
        os.makedirs(interfero_path)
    if not os.path.exists(cc_path):
        os.makedirs(cc_path)
    if not os.path.exists(log_path):
        os.makedirs(log_path)
    if not os.path.exists(metadata_path):
        os.makedirs(metadata_path)

    log_file = os.path.join(log_path, 'file_perp.log')
    logfile = open(log_file, 'w')
    print(f"product location: {os.path.join(product_location, str(int(frame_name[:3])), frame_name, 'interferograms')}", file = logfile)
    print(f"**********************************", file = logfile)
    ## end of creating folder
    
    interferogram_list = select_images_in_date_range(epochs_path, start_date, end_date)
    interferogram_list_file = os.path.join(log_path, 'interferogram_list.txt')
    with open(interferogram_list_file, 'w') as f:
        for interf in interferogram_list:
            f.write(f"{interf}\n")

    for direction in ['E', 'N', 'U', 'hgt', 'landmask']:
        source = os.path.join(product_location, str(int(frame_name[:3])), frame_name, 'metadata', f"{frame_name}.geo.{direction}.tif")
        destination = os.path.join(metadata_path, f"{frame_name}.geo.{direction}.tif")
        shutil.copy(source, destination)
    source = os.path.join(product_location, str(int(frame_name[:3])), frame_name, 'metadata', f"baselines")
    destination = os.path.join(metadata_path, f"baselines")
    shutil.copy(source, destination)

    for interf in interferogram_list:
        print(interf, end='')

        source = os.path.join(product_location, str(int(frame_name[:3])), frame_name, 'interferograms', interf, interf + '.geo.diff_pha.tif')
        source2 = os.path.join(product_location, str(int(frame_name[:3])), frame_name, 'interferograms', interf, interf + '.geo.diff_unfiltered_pha.tif')
        source3 = os.path.join(product_location, str(int(frame_name[:3])), frame_name, 'interferograms', interf, interf + '.geo.cc.tif')
        destination = os.path.join(interfero_path, interf + '.geo.diff_pha.tif')
        destination2= os.path.join(interfero_path, interf + '.geo.diff_unfiltered_pha.tif')
        destination3 = os.path.join(cc_path, interf + '.geo.cc.tif')

        if os.path.exists(source):
            if os.path.exists(destination) or os.path.exists(destination2):
                print(" interferogram is copied. skip")
                continue
            else:
                shutil.copy(source, destination)
                shutil.copy(source3, destination3)
                print(f" interferogram is copied to {destination}")
        else:
            if os.path.exists(source2):
                if os.path.exists(destination2):
                    print(" interferogram is copied. skip")
                    continue
                else:
                    shutil.copy(source2, destination2)
                    shutil.copy(source3, destination3)
                    print(f" interferogram is copied to {destination2}")
            else:
                print(" interferogram is not exist!")
                print(interf, "interferogram is not exist!")


def main():
    parser = argparse.ArgumentParser(description='Prepare files for SBAS processing')
    parser.add_argument('-f', dest='frame_name', metavar='frame name', type=valid_frame, required=True, help='frame name')
    parser.add_argument('-s', dest='start_date', metavar='start date', type=valid_date, required=True, help='start date')
    parser.add_argument('-e', dest='end_date', metavar='end date', type=valid_date, required=True, help='end date')
    parser.add_argument('-d', dest='work_path', metavar='work path', type=str, required=True, help='work path')
    args = parser.parse_args()
    perp_file(args.work_path, args.frame_name, args.start_date, args.end_date)

if __name__ == "__main__":
    main()
