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

def get_filelist(path):
    return [d for d in os.listdir(path) if os.path.isdir(os.path.join(path, d))]

def create_interferogram_list(epoch_list, frame_name):
    valid_interferograms = []
    i = 0
    while i < len(epoch_list) - 1:
        a, b = epoch_list[i], epoch_list[i + 1]
        interf = f"{a}_{b}"
        source = os.path.join(product_location, str(int(frame_name[:3])), frame_name, 'interferograms', interf, interf + '.geo.diff_pha.tif')
        source2 = os.path.join(product_location, str(int(frame_name[:3])), frame_name, 'interferograms', interf, interf + '.geo.diff_unfiltered_pha.tif')
        if os.path.exists(source) or os.path.exists(source2):
            valid_interferograms.append(interf)
            i += 1
        else:
            epoch_list.pop(i + 1)
            if i >= len(epoch_list) - 1:
                break
    return valid_interferograms

def file_perp(frame_name, start_date, end_date):
    ## create folder
    work_path = os.environ.get('BATCH_CACHE_DIR')
    epochs_path = os.path.join(product_location,str(int(frame_name[:3])),frame_name,'epochs')

    if os.path.exists(work_path):
        print("Start files perparation")
    else:
        print("Please set $BATCH_CACHE_DIR first!")
        exit()

    if not os.path.exists(epochs_path):
        print(f"please enter correct frame name")
        exit()

    proj_path = os.path.join(work_path, frame_name + '_ICA')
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

    ## copy files
    epoch_list = get_filelist(epochs_path)
    
    # filter epoch list by date range
    epoch_list = [epoch for epoch in epoch_list if start_date <= epoch <= end_date]
    
    interferogram_list = create_interferogram_list(epoch_list, frame_name)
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
            if os.path.exists(destination):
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
                print(interf, "interferogram is not exist!", file = logfile)

    print("Complete files preparation")

    logfile.close()

    ## end of copying files

def main():
    parser = argparse.ArgumentParser(description="ICA files perparation for all available data")
    
    # add arguments
    parser.add_argument("-f", dest="frame", metavar='frame', type=valid_frame, required=True, help="from LiCSAR portal")
    parser.add_argument("-s", dest="start", metavar='start date', type=valid_date, help="format: YYYYMMDD, default: 20140401")
    parser.add_argument("-e", dest="end", metavar='end date', type=valid_date, help="format: YYYYMMDD， default: today")

    # parse arguments
    args = parser.parse_args()

    # set default values
    if args.start is None:
        args.start = datetime.strptime("20140401", "%Y%m%d").strftime("%Y%m%d")
    if args.end is None:
        args.end = datetime.today().strftime("%Y%m%d")

    # validate date range
    if args.start > args.end:
        print("Start date cannot be later than end date.")
        exit()
    if args.end > datetime.today().strftime("%Y%m%d"):
        print("End date cannot be later than today.")
        exit()
    
    print(f"Start Date: {args.start}")
    print(f"End Date: {args.end}")

    # if no -f argument, print help
    if args.frame is None:
        parser.print_help()
    else:
        print(f"Frame Name: {args.frame}")
        file_perp(args.frame, args.start, args.end)

if __name__ == "__main__":
    main()