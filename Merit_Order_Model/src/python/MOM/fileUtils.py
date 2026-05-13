'''
This file contains the ImportFiles and ExportFiles classes used as tools to read/save files and standardize the
interface among PZEM models.

Creator: Rafael Coradi Leme
version: 0.3
requirements:
        'pandas>=1.2.4',
        'polars>=0.16.2',
        'mat4py>=0.5.0'
'''

# -*- coding: utf-8 -*-
import os, shutil
# import time
from io import StringIO
from mat4py import loadmat, savemat

from polars import Utf8, Float64, read_csv, read_parquet, from_pandas, when, col, DataFrame
from polars import DataFrame as PolarsDataFrame
from pandas import read_pickle, to_pickle
from pandas import DataFrame as PandasDataFrame

newline = '\n'

_fileFormat = {
    'csv': 'csv',
    'parquet': 'parquet',
    'matlab': 'mat', 'mat': 'mat',
    'pickle': 'pkl', 'pkl': 'pkl',
}


_switch = {
    'list': lambda x, y: _list(x, **y),
    'dataframe': lambda x, y: _DataFrame(x, **y),
}

# class typeSwitch():
def typeSwitch(output, **kwargs):
    '''
    Class to switch data format to Pola.rs

    Currently, it is able to convert the followings data type to polars.DataFrame:
        - list of string with comma/semicomma separated values
        - pandas.DataFrame
    '''
    default = "The {} data format is not available!".format(type(output).__name__)
    # return getattr(self, type(output).__name__, lambda: default)(output, **kwargs)
    try:
        # return globals()['_{}'.format(type(output).__name__)](output, **kwargs)
        fileType = type(output).__name__.lower()
        data = _switch[fileType](output, kwargs) if fileType in _switch.keys() else None

    except Exception as err:
        print(err)
        print(default)
        data = None

    return data

def _list(output, **kwargs):
    ncols = len(output[0].split(';'))
    if 'dtypes' in kwargs.keys():
        dtypes = kwargs.pop('dtypes')
    else:
        dtypes = [Utf8] + [Float64] * (ncols - 1)

    if ',' in output[-1]: # converts the decimal separator
        output = [x.replace('.', '').replace(',', '.') for x in output]

    n_threads = kwargs.pop('n_threads', 1)
    return read_csv(StringIO('\n'.join(output)), n_threads=n_threads, dtypes=dtypes, **kwargs)


def _DataFrame(output, **kwargs):
    if isinstance(output, PandasDataFrame):
        return from_pandas(output)
    elif isinstance(output, PolarsDataFrame):
        return output
    else:
        print('The DataFrame is not recognised. Check the package used. It accepts only Pola.rs and Pandas')

def _2df(output, **kwargs):
    ncols = len(output[0].split(';'))
    dtypes = [Utf8] + [Float64] * (ncols - 1)
    if ',' in output[-1]: # converts the decimal separator
        output = [x.replace('.', '').replace(',', '.') for x in output]

    n_threads = kwargs.pop('n_threads', 1)
    return read_csv(StringIO('\n'.join(output)), n_threads=n_threads, dtypes=dtypes, **kwargs)


def _adjust_filename(strFile, fileType):
    fileExtension = os.path.splitext(strFile)[-1].lower().replace('.','')

    if fileType is None:
        if not fileExtension.lower().endswith(tuple(_fileFormat.values())):
            fileType = 'csv'
            print('fileType is not provided and file name does not contains acceptable extension.')
            print('Using fileType="csv" as default')
        else:
            fileType = fileExtension

    if fileExtension != fileType.lower():
        strFile = strFile.replace(fileExtension, _fileFormat[fileType.lower()])

    return strFile, fileType

# ----------------------------------------------------------------------------------------------------------------------
# ----------------------------------------------------------------------------------------------------------------------
# WRITING FILE SECTION
_errorMsgSaving = '\nOUTPUT WHEN FILE WRITTING:\n{}\n'

_to ={
  'csv'    : lambda x, y, z: _to_csv(x, y, **z),
  'parquet': lambda x, y, z: _to_parquet(x, y, **z),
  'pickle' : lambda x, y, z: _to_pickle(x, y, **z),
  'pkl'    : lambda x, y, z: _to_pickle(x, y, **z),
  'matlab' : lambda x, y, z: _to_matlab(x, y, **z),
  'mat'    : lambda x, y, z: _to_matlab(x, y, **z),
}



def CSVerror(output=None):
    print(_errorMsgSaving.format(output))
    raise Exception("The write to the CSV file did not work, check the above logging")


def _to_csv(strTmpFile=None, output=None, **kwargs):
    '''This function writes the output to strTmpFile in CSV format'''
    # Write in (temp) export file
    if type(output).__name__ == 'list':
        # writing using a list of strings
        with open(strTmpFile, 'w') as fOutput:
            try:
                fOutput.write(newline.join(output) + newline)
            except:
                CSVerror()
    else:
        # writing using polars
        try:
            df = typeSwitch(output, **kwargs)
            df.write_csv(strTmpFile, **kwargs)
        except:
            CSVerror(output)

    return

def _to_parquet(strTmpFile=None, output=None, **kwargs):
    try:
        df = typeSwitch(output, **kwargs)
        df.write_parquet(strTmpFile)
    except:
        print(_errorMsg.format(df))
        raise Exception("The write to the PARQUET file did not work, check the above logging")
    return

def _to_pkl(strTmpFile=None, output=None, **kwargs):
    _to_pickle(strTmpFile, output, **kwargs)
    return

def _to_pickle(strTmpFile=None, output=None, **kwargs):
    try:
        df = typeSwitch(output, **kwargs)
        df.to_pandas().to_pickle(strTmpFile)
    except:
        print(_errorMsgSaving.format(df))
        raise Exception("The write to the PICKLE file did not work, check the above logging")
    return

def _to_mat(strTmpFile=None, output=None, **kwargs):
    _to_matlab(strTmpFile, output, **kwargs)
    return

def _to_matlab(strTmpFile=None, output=None, **kwargs):
    try:
        df = typeSwitch(output, **kwargs)
        # savemat(strTmpFile, mdict={'columns': list(df.columns), 'values':df.to_numpy()}, do_compression=False)
        savemat(strTmpFile, df.to_dict(as_series=False))
    except:
        print(_errorMsg.format(df))
        raise Exception("The write to the MAT file did not work, check the above logging")
    return

def ExportFiles(strExportFile, outputData,
             exportPath='', exportPathTemp='', moveFile=False, doRename=[], fileType=None, **kwargs):

    '''
    This function export the files from the local drive to the desired location.
    It uses the package Pola.rs (https://www.pola.rs/) to save the data as CSV and PARQUET, the package Pandas to save
    to PICKLE and package Mat4py (https://pypi.org/project/mat4py/) to save to MATLAB.

    Input:
        strExportFile -> a string with the file name of the output file. If the extension of strExportFile is available
                         and fileType=None, ImportFiles uses strExportFile extension as fileType. The function also
                         replaces extension by the desired file format. If the extension of strExportFile is not
                         available and fileType=None, it uses CSV.
        outputData -> output data to be saved. It may be either a list of strings where each list input is a CSV row or
                      a DataFrame (Polars or Pandas)
        exportPath (optional) -> a string containing the path to save strExportFile.
        exportPathTemp (optional) -> a string containing path used for saving temporary files. If
                                     exportPathTemp == exportPath, no temporary file is used.
        moveFile (optional) -> boolean the defines if the temporary files must be moved from exportPathTemp to
                               exportPath. If moveFile==False, temporary files are copied instead o moved to exportPath.
        doRename (optional) -> a list containing the eventual strings to rename the strExportFile. If the list is not
                               empty, doRename[1] replaces doRename[0] in the file name to be exported.
        fileType -> string containing the output file format. If fileType=None, ExportFiles uses the strExportFile
                    extension to set fileType The available output formats are:
                        - fileType = None (Default)
                        - fileType = 'csv'
                        - fileType = 'parquet'
                        - fileType = 'pickle' or 'pkl'
                        - fileType = 'matlab' or 'mat'

        kwargs  (optional) -> used to pass parameters to Pola.rs functions. For instance passing sep=';', defines the
                              separator of CSV format and outputData, when the latest is list of strings.
                              for detailed info on **kwargs, visit the following web pages:
                              https://pola-rs.github.io/polars/py-polars/html/reference/api/polars.read_csv.html
                              https://pola-rs.github.io/polars/py-polars/html/reference/api/polars.DataFrame.write_csv.html#polars.DataFrame.write_csv

    Output:
       This function has no output (returns None). It saves the outputData to exportPath+strExportFile.

    Examples:
        filename = 'name_of_the_file.csv'

        Saving the filename as CSV file:
            data = Export(filename, data)
            or
            data = Export(filename, data, fileType='csv')

        Saving the filename as CSV file specifying the character separating values:
            data = Export(filename, data, fileType='csv', sep=';')

        Saving the filename as PARQUET file:
            data = Export(filename, data, fileType='parquet')
            or
            filename = 'name_of_the_file.parquet'
            data = Export(filename, data, fileType='parquet')

        Saving the filename as PICKLE file:
            data = Export(filename, data, fileType='pickle')
            or
            data = Export(filename, data, fileType='pkl')
            or
            filename = 'name_of_the_file.pkl'
            data = Export(filename, data, fileType='pickle')
            or
            filename = 'name_of_the_file.pkl'
            data = Export(filename, data, fileType='pkl')

        Saving the filename as MATLAB file:
            data = Export(filename, data, fileType='matlab')
            or
            data = Export(filename, data, fileType='mat')
            or
            filename = 'name_of_the_file.mat'
            data = Export(filename, data, fileType='matlab')
            or
            filename = 'name_of_the_file.mat'
            data = Export(filename, data, fileType='mat')

    '''
    # adjusting the filename to file format
    strExportFile, fileType = _adjust_filename(strExportFile, fileType)

    # If the temp location equals the final location we don't store local first
    if exportPath == exportPathTemp:
        storeFirstLocal = False
    else:
        storeFirstLocal = True

    # define export locations and remove if file aleady exisits
    strFinalFile = os.path.join(exportPath, strExportFile)
    if os.path.isfile(strFinalFile): os.remove(strFinalFile)
    if storeFirstLocal:
        strTmpFile = os.path.join(exportPathTemp, strExportFile)
        if os.path.isfile(strTmpFile): os.remove(strTmpFile)
    else:  # if storeFirstLocal == False files the tmp filename is the final filename
        strTmpFile = strFinalFile

    if doRename is not None and doRename:
        print('RENAMING!!!!!!!!')
        strTmpFile = str.replace(strTmpFile, doRename[0], doRename[1])

    # Saving the file according format
    if fileType in _to.keys():
        _to[fileType](strTmpFile, outputData, kwargs)
    else:
        print('typeFile = {} is not available'.format(fileType.upper()))

    # if files are stored local decide to move or copy to final location
    if storeFirstLocal:
        if moveFile:
            shutil.move(strTmpFile, strFinalFile)
        else:
            shutil.copy(strTmpFile, strFinalFile)

    return


# ----------------------------------------------------------------------------------------------------------------------
# ----------------------------------------------------------------------------------------------------------------------
# READING SECTION
_errorMsg = '\nOUTPUT WHEN FILE LOADING:\n{}\n'

_from ={
  'csv'    : lambda x, y: _from_csv(x, **y),
  'parquet': lambda x, y: _from_parquet(x, **y),
  'pickle' : lambda x, y: _from_pickle(x, **y),
  'pkl'    : lambda x, y: _from_pickle(x, **y),
  'matlab' : lambda x, y: _from_matlab(x, **y),
  'mat'    : lambda x, y: _from_matlab(x, **y),
}

def _from_csv(strImportFile, **kwargs):

    # t0 = time.time()
    cols = []
    usecols = kwargs.pop('usecols', None)
    kwargs['columns'] = kwargs.pop('columns', None) if usecols is None else usecols
    cols = [] if kwargs['columns'] is None else kwargs['columns']

    delimiter = kwargs.pop('delimiter', None)
    delimiter = kwargs.pop('sep', None) if delimiter is None else delimiter
    kwargs['separator'] = kwargs.pop('separator', ',') if delimiter is None else delimiter

    kwargs['has_header'] = kwargs.pop('header', True)
    kwargs['has_header'] = False if kwargs['has_header'] is None else kwargs['has_header']

    getrid = kwargs.pop('dayfirst', None)
    have2convert_decimal = kwargs.pop('decimal', '.') != '.'
    n_threads = kwargs.pop('n_threads', 1)
    # try_parse_dates = kwargs.pop('try_parse_dates', True)

    # t1 = round(time.time() - t0, 2)
    # print(f'Elapsed time in adjusting parameters: {str(t1)}')

    # t0 = time.time()
    # dealing with different polars release
    try:
        data = read_csv(strImportFile, n_threads=n_threads, **kwargs)
    except:
        kwargs['sep'] = kwargs.pop('separator', ',')
        data = read_csv(strImportFile, n_threads=n_threads, **kwargs)

    # t1 = round(time.time() - t0, 2)
    # print(f'Elapsed time in reading the file: {str(t1)}')

    # t0 = time.time()
    if have2convert_decimal:
        # Getting the columns to convert to Float
        test_valuedate = ','.join([x.lower() for x in data.columns])
        conversionIgnore = ['date', 'day', 'year', 'tranch']
        skip_column_1 = int(any([test_valuedate.__contains__(ig) for ig in conversionIgnore]))
        _loop = dict(zip(data.columns[skip_column_1:], data.dtypes[skip_column_1:]))
        cols2convert = [c for c in _loop if _loop[c] == Utf8]

        # Do not convert the following columns
        if 'Runname' in cols2convert:
            cols2convert.remove('Runname')

        if cols2convert:
            data = data.with_columns([when(col(Utf8).str.lengths() == 0).then('0').otherwise(col(Utf8)).keep_name()])
            data = data.with_columns(col(cols2convert).str.replace_all(r"\.", "").str.replace(",", ".").cast(Float64))

    # t1 = round(time.time() - t0, 2)
    # print(f'Elapsed time in adjusting data format: {str(t1)}')

    return data
    # if 'columns' in [*kwargs]:
    #     kwargs['usecols'] = kwargs.pop('columns')
    # return from_pandas(pandas.read_csv(strImportFile, **kwargs))

def _from_parquet(strImportFile, **kwargs):
    getrid = kwargs.pop('sep', None)
    getrid = kwargs.pop('delimiter', None)
    getrid = kwargs.pop('decimal', None)
    parallel = kwargs.pop('parallel', 'none')
    return read_parquet(strImportFile, parallel=parallel, **kwargs)

def _from_pickle(strImportFile, **kwargs):
    cols = kwargs.pop('columns', None)
    if cols is None:
        cols = kwargs.pop('usecols', None)

    if cols is None:
        data = from_pandas(read_pickle(strImportFile))
    else:
        data = from_pandas(read_pickle(strImportFile)[cols])
    return data

def _from_pkl(strImportFile, **kwargs):
    return _from_pickle(strImportFile, **kwargs)

def _from_matlab(strImportFile, **kwargs):
    cols = kwargs.pop('columns', None)
    if cols is None:
        cols = kwargs.pop('usecols', None)

    data = DataFrame(loadmat(strImportFile))
    return data if cols is None else data.select(cols)

def _from_mat(strImportFile, **kwargs):
    return _from_matlab(strImportFile, **kwargs)


def ImportFiles(strImportFile, fileType=None, **kwargs) -> DataFrame:
    '''
    This function imports data from the files
    It uses the packages Pola.rs (https://www.pola.rs/) to load from CSV and PARQUET, the package Pandas to load from
    PICKLE and package Mat4py (https://pypi.org/project/mat4py/) to load from MATLAB.

    Input:
        strImportFile -> a string with the file name (full path) of the output file. If the extension of strImportFile
                         is available and fileType=None, ImportFiles uses strImportFile extension as fileType. The
                         function also replaces extension by the desired file format. If the extension of strImportFile
                         is not available and fileType=None, it uses CSV.
        fileType -> string containing the output file format. If fileType=None, ExportFiles uses the strExportFile
                    extension to set fileType The available output formats are:
                        - fileType = None (Default)
                        - fileType = 'csv'
                        - fileType = 'parquet'
                        - fileType = 'pickle' or 'pkl'
                        - fileType = 'matlab' or 'mat'

        kwargs  (optional) -> used to pass parameters to Polars, Pandas, and Mat4py functions. For instance passing
                              sep=';', defines the separator of CSV format and outputData, when the latest is list of
                              strings.
                              for detailed info on **kwargs, visit the following web pages:
                              https://pola-rs.github.io/polars/py-polars/html/reference/api/polars.read_csv.html
                              https://pola-rs.github.io/polars/py-polars/html/reference/api/polars.DataFrame.write_csv.html#polars.DataFrame.write_csv
                              https://pandas.pydata.org/docs/reference/api/pandas.read_pickle.html
                              https://github.com/nephics/mat4py/


    Output:
       This function returns a Polars data frame (polars.internals.dataframe.frame.DataFrame) with the loaded data. To
       convert the Output to other formats, use Polars.DataFrame export methods such as ".to_pandas", ".to_numpy()", etc.
       See: https://pola-rs.github.io/polars/py-polars/html/reference/dataframe/export.html for available export methods.

    Examples:
        filename = 'name_of_the_file.csv'

        Loading the filename as CSV file:
            data = ImportFiles(filename)
            or
            data = ImportFiles(filename, 'csv')

        Loading the filename as CSV file specifying the character separating values and decimal character:
            data = ImportFiles(filename, 'csv', sep=';', decimal=',')

        Loading the filename as PARQUET file:
            data = ImportFiles(filename, 'parquet')
            or
            filename = 'name_of_the_file.parquet'
            data = ImportFiles(filename, 'parquet')

        Loading the filename as PICKLE file:
            data = ImportFiles(filename, 'pickle')
            or
            data = ImportFiles(filename, 'pkl')
            or
            filename = 'name_of_the_file.pkl'
            data = ImportFiles(filename, 'pickle')
            or
            filename = 'name_of_the_file.pkl'
            data = ImportFiles(filename, 'pkl')

        Loading the filename as MATLAB file:
            data = ImportFiles(filename, 'matlab')
            or
            data = ImportFiles(filename, 'mat')
            or
            filename = 'name_of_the_file.mat'
            data = ImportFiles(filename, 'matlab')
            or
            filename = 'name_of_the_file.mat'
            data = ImportFiles(filename, 'mat')
    '''

    # adjusting the filename to file format
    strImportFile, fileType = _adjust_filename(strImportFile, fileType)
    return _from[fileType](strImportFile, kwargs) if fileType in _from.keys() else None

