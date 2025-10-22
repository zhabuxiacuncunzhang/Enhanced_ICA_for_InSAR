import os
import re
import argparse
from clip import clip_tif, read_aoi

def valid_frame(s):
    pattern = r'^\d{3}[AD]_\d{5}_\d{6}$'  
    if not bool(re.fullmatch(pattern, s)): 
        raise argparse.ArgumentTypeError(f"please enter correct frame name")
    return s

def main():
    parser = argparse.ArgumentParser(description="Clip interferograms and coherence files.")
    parser.add_argument("-f", dest="frame", metavar='frame', type=valid_frame, required=True, help="from LiCSAR portal")
    parser.add_argument('-a', dest="aoi_file", metavar="aoi file", type=str, required=True, help="Path to the AOI file containing bounding box coordinates")
    args = parser.parse_args()

    work_path = os.environ.get('BATCH_CACHE_DIR')
    if not work_path:
        print("Please set $BATCH_CACHE_DIR first!")
        exit()

    interferograms_dir = os.path.join(work_path, args.frame + '_ICA', 'interferograms')
    cc_dir = os.path.join(work_path, args.frame + '_ICA', 'cc')
    metadata_dir = os.path.join(work_path, args.frame + '_ICA', 'metadata')
    output_interferograms_dir = os.path.join(work_path, args.frame + '_ICA', 'interferograms_clip')
    output_cc_dir = os.path.join(work_path, args.frame + '_ICA', 'cc_clip')
    output_metadata_dir = os.path.join(work_path, args.frame + '_ICA', 'metadata_clip')

    min_lon, min_lat, max_lon, max_lat = read_aoi(args.aoi_file)

    clip_tif(interferograms_dir, output_interferograms_dir, min_lon, min_lat, max_lon, max_lat)
    clip_tif(cc_dir, output_cc_dir, min_lon, min_lat, max_lon, max_lat)
    clip_tif(metadata_dir, output_metadata_dir, min_lon, min_lat, max_lon, max_lat, if_check=False)

if __name__ == "__main__":
    main()