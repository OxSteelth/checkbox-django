import os
from datetime import datetime, timedelta
import csv

path = r'C:\Users\sinma\Desktop\data\New folder\HHR'

# Rename all HHR files

target_read_date = datetime(year=2020, month=1, day=1)

for filename in os.listdir(path):

    prefix = 'MTRX_E_TTTL_HHR_INITIAL_'

    rundate = target_read_date + timedelta(days=1)

    target_read_date_f = target_read_date.strftime('%Y%m%d')
    rundate_f = rundate.strftime('%Y%m%d')

    suffix = '0001'

    fn = prefix + target_read_date_f + '_' + rundate_f + '_' + suffix

    os.rename(os.path.join(path,filename), os.path.join(path, fn +'.csv'))

    target_read_date = rundate


# convert data to reflect filename

for f in os.listdir(path):

    year = int(f[24:28])
    month = int(f[28:30])
    day = int(f[30:32])

    dt = datetime(year=year, month=month, day=day)

    with open(os.path.join(path, f), "r") as inputfile:
        newText = inputfile.read().replace('2018-04-26T', dt.strftime('%Y-%m-%d') + 'T')

    with open(os.path.join(path, f), "w") as outputfile:
        outputfile.write(newText)


# replace end of day line reading as monotonically increasing by 9.39 per day
prev_kwh = 4000
for f in os.listdir(path):

    updated_kwh = '%.2f' % (float(prev_kwh) + 9.51)

    with open(os.path.join(path, f), "r") as inputfile:
        newText = inputfile.read().replace('4384', updated_kwh)

    with open(os.path.join(path, f), "w") as outputfile:
        outputfile.write(newText)

    prev_kwh = updated_kwh