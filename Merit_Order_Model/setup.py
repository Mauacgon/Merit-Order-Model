import setuptools

long_description = "MOM - Merit Order Model"


# ===============================
setuptools.setup(
    name = 'merit_order_model', 
    version = '1.0',
    author = "bicc-data-science",
    author_email = "your-email@pzem.nl",
    description = "bicc data science model",
    package_dir = {
        '' : 'src/python'
        },
    long_description = long_description,
    long_description_content_type = "text/markdown",
    url = "https://dev.azure.com/pzemdevops/BICC%20Data%20Science/_git/MOM_Merit_Order_Model",
    packages = setuptools.find_packages('src/python'),
    classifiers = [
        "Programming Language :: Python :: 3",
        "Operating System :: OS Independent",
    ],
    python_requires = '>=3.7',
    platforms = ['any'],
    install_requires = [
        'pandas==1.5.3',
        'numpy==1.26.4',
        'numba==0.60.0',
        'joblib==1.0.1',
        'xlrd==2.0.1',
        'openpyxl==3.0.10',
        'pyyaml==6.0',
        'pyxlsb==1.0.10',
        'scipy==1.10.0',
        'polars==0.16.14',
        'mat4py==0.5.0',
        'numpy_financial==1.0.0',
        #'xgboost==2.1.3',
        'xgboost==2.0.2',
        'statsmodels==0.13.5',
        'scikit-learn==1.1.3',
        'arch'
        ]


)
