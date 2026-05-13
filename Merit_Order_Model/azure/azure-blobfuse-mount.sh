mkdir -p /dbfs/mnt/silver && blobfuse2 mount /dbfs/mnt/silver --config-file=/workspaces/MOM_Merit_Order_Model/azure/azure-blobfuse-config-silver.yaml
git config --global credential.useHttpPath true
