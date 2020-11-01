import boto3
import psycopg2

import paramiko
import pysftp

# Note: Files should be transferred using binary rather than ASCII format

trader = 'TTTL'
bucket = '3tcompany'
known_hosts_file = r'utils/known_hosts'

##################################
# SECURITY CHECKS AND VALIDATION #
##################################

def hostkey(host, user, pw, port, known_hosts=known_hosts_file):

    try:
        # raise RuntimeError("Temporarily disabling host key checking")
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