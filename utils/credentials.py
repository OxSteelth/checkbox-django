import boto3
import psycopg2

import paramiko
import pysftp

# MEP_IHUB: Input SFTP access details
host_mep_ihub = 'ftp-x.ihub-services.net'
user_mep_ihub = 'thethreetasters_u'
pw_mep_ihub = 'gQdHxNvs5EFM5n5ndmlZ'
port_mep_ihub = 6022

# MEP_VECTOR: Input SFTP access details
host_mep_vect = 'ftp-x.ihub-services.net'
user_mep_vect = 'thethreetasters_u'
pw_mep_vect = 'gQdHxNvs5EFM5n5ndmlZ'
port_mep_vect = 6022

# REGISTRY: Input SFTP access details
host_registry = 'ftp-x.ihub-services.net'
user_registry = 'thethreetasters_u'
pw_registry = 'gQdHxNvs5EFM5n5ndmlZ'
port_registry = 6022

# RECONCILIATION: Input SFTP access details
host_reconciliation = 'ftp-x.ihub-services.net'
user_reconciliation = 'thethreetasters_u'
pw_reconciliation = 'gQdHxNvs5EFM5n5ndmlZ'
port_reconciliation = 6022

# Note: Files should be transferred using binary rather than ASCII format

trader = 'TTTL'
bucket = '3tcompany'
known_hosts_file = r'utils/known_hosts'

##################################
# SECURITY CHECKS AND VALIDATION #
##################################

def hostkey(host, user, pw, port, known_hosts=known_hosts_file):

    try:
        raise RuntimeError("Temporarily disabling host key checking")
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

known_hosts_mep_ihub = hostkey(host=host_mep_ihub,
    user=user_mep_ihub,
    pw=pw_mep_ihub,
    port=port_mep_ihub,
    known_hosts=known_hosts_file)

known_hosts_mep_vect = hostkey(host=host_mep_vect,
    user=user_mep_vect,
    pw=pw_mep_vect,
    port=port_mep_vect,
    known_hosts=known_hosts_file)

known_hosts_registry = hostkey(host=host_registry,
    user=user_registry,
    pw=pw_registry,
    port=port_registry,
    known_hosts=known_hosts_file)

known_hosts_reconciliation = hostkey(host=host_reconciliation,
    user=user_reconciliation,
    pw=pw_reconciliation,
    port=port_reconciliation,
    known_hosts=known_hosts_file)