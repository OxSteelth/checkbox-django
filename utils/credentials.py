import boto3
import psycopg2

import paramiko
import pysftp

# Input SFTP access details
host = 'ftp-x.ihub-services.net'
# 'sftpuat.electricityregistry.co.nz'
user = 'thethreetasters_u'
# r'cnw\username'
pw = 'gQdHxNvs5EFM5n5ndmlZ'
# r''
port = 6022
# 22

# Note: Files should be transferred using binary rather than ASCII format

trader = 'TTTL'
bucket = '3tcompany'
known_hosts_file = r'utils/known_hosts'

# SWITCH TO PRODUCTION SFTP SERVER WHEN COMPLETE
# host_prod = 'sftp.electricityregistry.co.nz'
# user_prod = 'cnw\'
# pw_prod = ''
# port_prod = 22

# Credentials for PSQL
psql_db_name = 'nzelectricity'
psql_user = 'msin'
psql_pw = '3Tcompany2019'
psql_host = 'rds-postgresql-3tcompany.c5aeur0d36k0.ap-southeast-2.rds.amazonaws.com'
psql_port = '5432'

##################################
# SECURITY CHECKS AND VALIDATION #
##################################

def hostkey(host=host, user=user, pw=pw, port=port, known_hosts= known_hosts_file):

    try:
        cnopts = pysftp.CnOpts(knownhosts=known_hosts)
        cnopts.get_hostkey(host)
        with pysftp.Connection(host, username=user, password=pw, port=port, cnopts = cnopts) as sftp:
            print('Connected to SFTP - hostkey exists')
    except Exception as e:
        print('No hostkey detected', e)
        # # Backup loaded .ssh/known_hosts file
        # hostkeys = cnopts.hostkeys
        # # And do not verify host key of the new host
        # cnopts.hostkeys = None
        # print("New host - will accept any host key")
        # with pysftp.Connection(host, username=user, password=pw, port=port, cnopts = cnopts) as sftp:
        #     if hostkeys != None:
        #         print("Connected to new host, caching its hostkey")
        #         hostkeys.add(host, sftp.remote_server_key.get_name(), sftp.remote_server_key)
        #         hostkeys.save(pysftp.helpers.known_hosts())
    return known_hosts

known_hosts = hostkey()