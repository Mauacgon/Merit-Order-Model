# FROM databricksruntime/standard:10.4-LTS
FROM databricksruntime/standard:12.2-LTS

RUN apt update \
    && apt install -y wget curl software-properties-common apt-utils git python3-ipykernel libfuse3-dev fuse3 \
    && wget https://github.com/Azure/azure-storage-fuse/releases/download/blobfuse2-2.0.0-preview2/blobfuse2-2.0.0-preview.2-ubuntu-20.04-x86-64.deb \
    && apt install ./blobfuse2-2.0.0-preview.2-ubuntu-20.04-x86-64.deb

# Install dependencies.
WORKDIR /build
COPY setup.py setup.py
RUN mkdir -p src/python
RUN pip install .
RUN pip install seaborn matplotlib pyarrow

CMD /bin/sleep infinity