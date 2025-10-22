#!/bin/bash
source $LiCSARpath/lib/LiCSAR_bash_lib.sh
#10 is approx coh 0.04
cohthr=10

# M. Lazecky, 2021
# modified from unwrap_geo.sh by Xuesong Zhang, 2025

if [ -z $6 ]; then
    echo "parameters: ifgdir ccdir landmaskfile interferogram_list logdir resultsdir"
    exit
fi

ifgdir=$1
ccdir=$2
maskfile=$3
interferogram_list=$4
logdir=$5
resultsdir=$6



if [ ! -d $logdir ]; then
    mkdir $logdir
fi
if [ ! -d $resultsdir ]; then
    mkdir $resultsdir
fi

#this script will unwrap geocoded data...
#just set those files:

cd $ifgdir
mkdir temp 2>/dev/null
cd $pwd

cat $interferogram_list | while read line
do
    cd $ifgdir
    mkdir temp 2>/dev/null
    echo processing ${line}
    ifg=`echo $ifgdir/*${line}*.tif`
    coh=`echo $ccdir/*${line}*.tif`
    outunw=$resultsdir/${line}.geo.unw.tif

    if [ -f $outunw ]; then
        echo "already unwrapped"
        continue
    fi

    if [ -f $ifg ] && [ -f $coh ]; then
        #echo ok
        width=`gmt grdinfo $ifg | grep n_columns | rev | gawk {'print $1'} | rev`
        gmt grdedit -T $ifg -Gtemp/ifg.nc
        gmt grdedit $maskfile -T -R$ifg -Gtemp/mask.nc

        #preparing mask.nc
        echo "preparing masks"
        gmt grdmath $coh 0 NAN 0 GT 0 DENAN = temp/mask.outarea.nc
        gmt grdmath $coh 0 NAN $cohthr GT 1 DENAN = temp/mask.inarea.nc

        gmt grdcut -N1 temp/mask.nc -Gtemp/mask.landmask.nc -R$ifg
        gmt grdmath -N temp/mask.inarea.nc temp/mask.landmask.nc MUL = temp/mask.fullin.nc
        #for final masking
        gmt grdmath -N temp/mask.outarea.nc temp/mask.fullin.nc MUL = temp/mask.nc
        #for snaphu only - as we get segmentation faults in decorrelated ('grainy masked') areas..
        gmt grdmath -N temp/mask.outarea.nc temp/mask.landmask.nc MUL = temp/mask_snaphu.nc

        #gapfilling masked areas
        echo "gapfilling masked areas"
        cp temp/mask.fullin.nc temp/mask.fullin.georeg.nc
        if [ `gmt grdinfo temp/ifg.nc | grep "node reg" | grep -c 'Gridline'` == 1 ]; then
            gmt grdedit temp/ifg.nc -T -Rtemp/mask.fullin.georeg.nc
        fi
        gmt grdmath -N temp/ifg.nc 0 NAN 10 DENAN temp/mask.fullin.georeg.nc MUL 0 NAN = temp/ifg.masked.tofill.nc

        # echo "normally we would do sometimes looong NN filling using:"
        # echo "gmt grdfill temp/ifg.masked.tofill.nc -An -Gtemp/pha1.filled.nc"
        # echo "but now we just put zeroes, as (the new) snaphu seems ok with it"
        gmt grdmath -N temp/ifg.masked.tofill.nc 0 DENAN = temp/pha1.filled.nc
        
        if [ ! -f temp/pha1.filled.nc ]; then
            #echo "fill nans by zeroes failed - using that long NN filling"
            gmt grdfill temp/ifg.masked.tofill.nc -An -Gtemp/pha1.filled.nc
        fi
        gmt grdmath temp/pha1.filled.nc 10 NAN 0 NAN 0 DENAN = temp/pha1.nc

        #make binaries for snaphu:
        echo "unwrapping by snaphu"
        #input is phase only = snaphu needs phase in 0,2 pi
        gmt grdmath temp/pha1.nc PI ADD = temp/pha1.02pi.nc
        gmt grd2xyz -ZTLf -bof temp/pha1.02pi.nc > temp/pha1
        #convert coh to 0,1
        gmt grdmath $coh 255 DIV = temp/coh.nc
        gmt grd2xyz -ZTLf -bof temp/coh.nc > temp/coh1
        #export mask to 0,1 binary - using only the landmask now..
        gmt grd2xyz -ZTLc -bof temp/mask_snaphu.nc > temp/mask1

        #unwrap:
        cd temp
cat << EOF > snaphu.conf
STATCOSTMODE  DEFO
INFILEFORMAT  FLOAT_DATA
CORRFILEFORMAT  FLOAT_DATA
OUTFILEFORMAT FLOAT_DATA
RMTMPTILE TRUE
EOF
        snaphu -f snaphu.conf -M mask1 -o unw1 -c coh1 pha1 $width > $logdir/${line}.snaphu.log
        #now convert back to nc and re-include mask
        echo "converting to geotiff"
cat << EOF > unw2nc.py
import numpy as np
import xarray as xr
#
unw1 = np.fromfile('unw1',dtype=np.float32)
mask1 = xr.open_dataset('mask.nc')
a = mask1.copy(deep=True)
unw1 = unw1.reshape(a.z.shape)
unw1 = np.flip(unw1,axis=0)
#
a.z.values = unw1*mask1.z.values
a.z.values[a.z.values==0] = np.nan
a.z.values = a.z.values - np.nanmedian(a.z.values)
a.to_netcdf('unw1.nc')
EOF

python3 unw2nc.py

        #save and make preview
        gmt grdedit -T -R$ifg unw1.nc # to get same extents in geo coordinates
        gmt grdconvert -G$outunw=gd:GTiff -R$ifg unw1.nc # to convert to geotiff (ye, the -R is perhaps not necessary)
        create_preview_unwrapped $outunw >> $logdir/${line}.snaphu.log
        # just to make sure the geotiff has correct coord system information..
        gdal_edit.py -a_srs EPSG:4326 $outunw >> $logdir/${line}.snaphu.log

        # finally, for some reason, the final geotiff might have different resolution (noticed in one frame, ifg: 0.0005 resolution, unw: 0.000500059340). fixing this (lazy, slower) way:
        mv $outunw $outunw.tif
        gdalwarp2match.py $outunw.tif $ifg $outunw >> $logdir/${line}.snaphu.log
        rm $outunw.tif

    fi

    cd ..
    rm -rf temp
    rm -rf gmt.history
done

