import numpy as np
import numba
from MOM import DateTimeHelper
#from constants import PYTHON_VBA_INDEX_OFFSET

PYTHON_VBA_INDEX_OFFSET = 1
@numba.jit(nopython=True, cache=True)
def CreateResidualLoad(
    DataCenterDemand, corona_df, ApplyCorona, IDForecastErrors, Electrification, demandGrowthFactor,onshoreWindCapacity,offshoreWindCapacity,solarCapacity, heatPumps, EVDemand, 
    WindLocationCapacityOn, WindLocationCapacityOff,SolarLocationCapacity, Country_LFS, Location_LFS, Demand_LFS, Country_LFS_temp, Location_LFS_temp, Demand_LFS_temp, ElectrificationProfiles, nMonthlyExport, StepSizeHR, nFuels, nRenewables, nCountries,
    T, today, Tstart, ResidualLoad, DaysInMonth, RORProduction, CHPShape, ExoImports,exoFlowNameHist,exoFlowName, THist, HistoricRL, UseWeatherRuns, PriceRegions,
    HistoricRLID,exoFlowsHist,ResidualLoadID, Mindex2, DARampUp, DARampDown, IDRampUp, IDRampDown, CalculateIntraday, StepSizeD, WeatherRuns,
    ClusterID, ExpRenAtLoc, storageCapacity, negative_offshore_share: np.ndarray, negative_solar_share: np.ndarray, negative_onshore_share: np.ndarray
):
    N_BINS = 5 
    ResGeneration   = np.zeros((StepSizeHR, nCountries, 3, N_BINS), dtype=np.int32) # 3 hardcoded for the renewable types (1=offshore, 2=solar, 3=onshore)  
#====================================================================================================================    
    #Defining the variables based on the stepsize (days = 8, hours = 192)
    temperature     = np.ones((StepSizeHR, nCountries, 2), dtype=float) *- 100

    # + 4 is added to the shape to accomodate the possible replaced simulation values...
    GenTemp         = np.zeros((StepSizeHR, nMonthlyExport, nFuels + nRenewables + 8 + 4), dtype=np.int32)
    GenTempID       = np.zeros((StepSizeHR, nMonthlyExport, 4 + 4), dtype=np.int32)
    
    WSMCap          = np.zeros((StepSizeHR, 6), dtype=np.int32)
    importConDE     = np.zeros(StepSizeHR, dtype=float)
    FlexDemand      = np.zeros((nCountries, StepSizeD, 2), dtype=np.int32)
    renAtLoc        = np.zeros((StepSizeHR, 7, 30), dtype=np.int32)
    Cluster         = np.zeros(StepSizeHR, dtype=np.int16)
    CHPGeneration   = np.zeros((StepSizeHR, nCountries), dtype=float)
    DemandHR        = np.zeros((StepSizeHR, nCountries,3), dtype=np.int32)
    ExoFlows        = np.zeros((len(ResidualLoad), nCountries), dtype=np.int32)
    NameExoFlow     = np.zeros((len(ResidualLoad), exoFlowNameHist.shape[1]), dtype=np.int32)
    PeakDummy       = np.zeros(StepSizeHR, dtype=np.int16)
    yT, _, _        = DateTimeHelper.getYearMonthDayExcelDay(T)
    yTstart, _, _   = DateTimeHelper.getYearMonthDayExcelDay(Tstart)
    Yr              = yT - yTstart
    HPFlexFactor    = Electrification[Yr,2]
    EVFlexFactor    = Electrification[Yr,3]
    isOnshore       = [True, False, True, True, True, True, False, True, True, False, False, False, False, False, False, True, False, \
                       True, True, True, True, True, True, True, True, True, True, False, True, True]

#====================================================================================================================
#Adjusting the no. of days in months and year according to leap year or not. 
    if DateTimeHelper.isLeapYear(yT):
        DaysInMonth3 = [0, 31, 60, 91, 121, 152, 182, 213, 244, 274, 305, 335]
        daysInYear   = 366
    else:
        DaysInMonth3 = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334]
        daysInYear   = 365
    DaysInMonth2 = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334]
    
    for C in range(nCountries):
        #Getting the demandgrowth from the demandgrowthfactor matrix.
        ResidualLoad[StepSizeHR, C] = ResidualLoad[StepSizeHR-1, C]
        DemandGrowth                = demandGrowthFactor[Yr, C]
        
        for Tvalue_dayCount in range(StepSizeD):

            #====================================================================================================================            
            #Getting info regarding the dates
            Tvalue_date     = T + Tvalue_dayCount
            c_year, M, Tvalue_date_day = DateTimeHelper.getYearMonthDayExcelDay(Tvalue_date)
            M_ = M - 1      #Month no. is subtracted by -1 to consider python syntax.
            WeekNr = DateTimeHelper.weekNumberFromDateInt(T + Tvalue_dayCount) - PYTHON_VBA_INDEX_OFFSET   # WeekNr is offset corrected (-1)
            #VBA Weekday(date,2): Monday = 1, Tuesday = 2, etc.
            #Python date.isoweekday(): Monday = 1, Tuesday = 2, etc.
            DoW         = DateTimeHelper.getIsoWeekdayExcelDay(Tvalue_date) - PYTHON_VBA_INDEX_OFFSET   # DoW is offset corrected (-1)
            DoW2        = max(DoW-4,0)
            Hindex      = Tvalue_dayCount * 24   # Hindex is NOT offset corrected because Tvalue_dayCount already starts with 0
            DoYindex    = DaysInMonth3[M_] + Tvalue_date_day #Total no. of days from start of year till the present date.
            
            #====================================================================================================================
            #Calculating the wind, solar, heatpump and EVdemand cap. 
            #Capacity(year,country) + int (round(cap[year+1, country] - cap (year, country)/365*total no. of years from jan 1st to present day))            
            #StorageCapacity also includes the new build onshore wind and solar capacity.
            OnshoreWindCap      = onshoreWindCapacity[Yr, C]+ storageCapacity[4,Yr,C] + int(round((onshoreWindCapacity[Yr+1, C] - onshoreWindCapacity[Yr, C]) / daysInYear * DoYindex))
            OffshoreWindCap     = offshoreWindCapacity[Yr, C] + int(round((offshoreWindCapacity[Yr+1, C] - offshoreWindCapacity[Yr, C]) / daysInYear * DoYindex))
            #WindCap             = OnshoreWindCap + OffshoreWindCap
            SolarCap            = solarCapacity[Yr, C] +storageCapacity[5,Yr,C]+ int(round((solarCapacity[Yr+1, C] - solarCapacity[Yr, C]) / daysInYear * DoYindex))
            heatPumpCap         = heatPumps[Yr, C]+ int(round((heatPumps[Yr+1, C] - heatPumps[Yr, C]) / daysInYear * DoYindex))
            EVDemandCap         = EVDemand[Yr, C]+ int(round((EVDemand[Yr+1, C] - EVDemand[Yr, C]) / daysInYear * DoYindex))

            #====================================================================================================================  
            # this section determines the fraction of the total renewable generation that will be multiplied with the total
            # generation of each renewable type for each hour. In the YearlyInputs in the LTMO we specify the fraction per renewable type
            # right now we use 5 bins (see N_BINS variable at beginning of function). This fraction will later be matched with a 
            # plant in the plantlist (called Curtailemtn Offshore NL for example) and multiplied with its respective negative VOC to create a negative merit order.
            daily_neg_offshore_share = np.zeros(N_BINS, dtype=float)
            daily_neg_solar_share = np.zeros(N_BINS, dtype=float)
            daily_neg_onshore_share = np.zeros(N_BINS, dtype=float)

            for res_bin in range(0, N_BINS):
                daily_neg_offshore_share[res_bin] = negative_offshore_share[res_bin, Yr+1, C] 
                daily_neg_solar_share[res_bin] = negative_solar_share[res_bin, Yr+1, C] 
                daily_neg_onshore_share[res_bin] = negative_onshore_share[res_bin, Yr+1, C] 
            
            #====================================================================================================================      
            #Considering the 30 locations of the Netherlands
            if PriceRegions.Country[C] == 0:
                WindCapLoc      = np.zeros((30,2), dtype=np.int16)
                SolarCapLoc     = np.zeros((30,2), dtype=np.int16)
                for location in range(30):
                    WindCapLoc[location,0]    = WindLocationCapacityOn[Yr,location] + int(round((WindLocationCapacityOn[Yr+1,location] - WindLocationCapacityOn[Yr,location]) / daysInYear * DoYindex))
                    SolarCapLoc[location,0]   = SolarLocationCapacity[Yr,location] + int(round((SolarLocationCapacity[Yr+1,location] - SolarLocationCapacity[Yr,location]) / daysInYear * DoYindex))
                    WindCapLoc[location,1]    = WindLocationCapacityOff[Yr,location]
                    SolarCapLoc[location,1]   = SolarLocationCapacity[Yr,location]

            #====================================================================================================================
            #Getting the RunofRiver (ROR) value for the respective no. of days in a year
            ROR = RORProduction[DaysInMonth2[M_] + Tvalue_date_day - PYTHON_VBA_INDEX_OFFSET, C]
            
            #====================================================================================================================
            #Looping through each hour
            for H in range(24):
                
                if DoW < 5 and H >7 and H < 20: PeakDummy[Hindex + H] = 1  #Peak hours                 
                HoYindex = (DoYindex-1) * 24 + H  #(Total hours)
                # H ranges from 0 to 23. Hindex ranges from 0 to 7 * 24                
                
                #====================================================================================================================
                #Getting the ExoFlows and CHP info 
                CHPGeneration[Hindex + H, C]    = CHPShape[C, M_, DoW, H + PYTHON_VBA_INDEX_OFFSET]
                ExoFlows[Hindex + H, C]         = ExoImports[M_, DoW, H, C]
                #You need to collect the ExoFlows only once, so only collect when C==0
                if C == 0:  NameExoFlow[Hindex + H, :] =  exoFlowName[M_, DoW, H, :]
                            
                #====================================================================================================================                       
                if Tvalue_date <= THist:            
                    #Index Residual load? #Irl is offset corrected (-1) Irl is used to deal with the stepsize. 
                    Irl             = (Tvalue_date - Tstart) * 24 + H
                    Consumption     = HistoricRL[Irl, C, 0]
                    Consumption_temp= 0
                    OnshoreWind     = HistoricRL[Irl, C, 1]
                    OnshoreWind_temp= 0
                    OffshoreWind    = 0
                    OffshoreWind_temp = 0
                    EVProfile       = 0
                    HPProfile       = 0
                    DCProfile       = 0
                    Solar           = HistoricRL[Irl, C, 2]
                    Solar_temp      = 0
                    ROR             = HistoricRL[Irl, C, 3] 
                    temperature[H+Hindex,C,0] = HistoricRL[Irl, C, 4]
                    tempindex                 = max(Irl - 24*14,0)
                    temperature[H+Hindex,C,1] = 0.5 + np.mean(HistoricRL[tempindex:Irl+1, C,4]) # collect averge tempature of last fo weeks as proxy for cooling water temperature 
                    
                    if C > 3 and ROR > 5000:
                        ROR = max(RORProduction[DaysInMonth2[M_] + Tvalue_date_day - PYTHON_VBA_INDEX_OFFSET, C],5000)
                    if ROR == 0: 
                        ROR = RORProduction[DaysInMonth2[M_] + Tvalue_date_day - PYTHON_VBA_INDEX_OFFSET, C]
                    
                #====================================================================================================================
                #Reading the consumption/demand value.
                    if Consumption == 0:
                        Consumption             = int(round(Demand_LFS[WeekNr, DoW, H, C] * DemandGrowth))
                        Consumption_temp        = int(round(Demand_LFS_temp[WeekNr, DoW, H, C] * DemandGrowth))

                        if c_year >= 2020 and c_year <=2023 and ApplyCorona:
                            Consumption         *= corona_df[(Tvalue_date - 43831) * 24 + H, C]
                            Consumption_temp    *= corona_df[(Tvalue_date - 43831) * 24 + H, C]
                    elif C == 0:
                        if c_year >= 2020 and c_year <=2023 and ApplyCorona:
                            Consumption         *= corona_df[(Tvalue_date - 43831) * 24 + H, C]
                            Consumption_temp    *= corona_df[(Tvalue_date - 43831) * 24 + H, C]

                    if Irl < len(exoFlowsHist): 
                        ExoFlows[Hindex + H, C]         = exoFlowsHist[Irl, C]
                        if C == 0:  NameExoFlow[Hindex + H, :] =  exoFlowNameHist[Irl, :]
                        
                    if UseWeatherRuns:
                        if Tvalue_date > today: # and Tvalue_date.date() < (today +datetime.timedelta(days=14)):
                            Irl = ((Tvalue_date - today)-1) * 24 + H
                            if Irl < WeatherRuns.shape[0]:
                                if WeatherRuns[Irl,C,0] > 0 and C != 0: Consumption    = int(round(WeatherRuns[Irl,C,0] ))
                                if WeatherRuns[Irl,C,1] > 0: OnshoreWind    = int(round(WeatherRuns[Irl,C,1] ))
                                if WeatherRuns[Irl,C,2] > 0: Solar          = int(round(WeatherRuns[Irl,C,2] ))
                                Cluster[H + Hindex] = ClusterID[Irl]

                else:
                    Consumption         = int(round(Demand_LFS[WeekNr, DoW, H, C] * DemandGrowth))
                    Consumption_temp    = int(round(Demand_LFS_temp[WeekNr, DoW, H, C] * DemandGrowth))
                    EVProfile           = int(round(EVDemandCap*ElectrificationProfiles[DoW2,M_,H] *(1-EVFlexFactor)))
                    HPProfile           = int(round(heatPumpCap*ElectrificationProfiles[DoW2,M_+12,H]*(1-HPFlexFactor)))
                    DCProfile           = int(round(DataCenterDemand[Yr,WeekNr, DoW, H, C]))
                                       
                                        #######CORONA DEMAND REDUCTION###### 
                    if c_year >= 2020 and c_year <=2023 and ApplyCorona:
                        Consumption         *= corona_df[(Tvalue_date - 43831) * 24 + H, C]  #43831 iex excel notation for 1-1-2020
                        Consumption_temp    *= corona_df[(Tvalue_date - 43831) * 24 + H, C]  #43831 iex excel notation for 1-1-2020
                    
                    temperature[H+Hindex,C,0]   = Country_LFS[0,HoYindex, C]
                    tempindex                   = max(HoYindex - 24*14,0)
                    temperature[H+Hindex,C,1]   = 0.5 + np.mean(Country_LFS[0,tempindex:HoYindex+1, C])
                    
                    #########################################################################
                    #If Netherlands is the country, then the 30 locations are looped through#                    
                    #########################################################################
                    if PriceRegions.Country[C] == 0:
                        OffshoreWind    = 0
                        OnshoreWind     = 0
                        Solar           = 0

                        # Temp
                        OffshoreWind_temp    = 0
                        OnshoreWind_temp     = 0
                        Solar_temp           = 0
                        
                        for location in range(30):
                            if isOnshore[location]:
                                OnshoreWind    += int(round(WindCapLoc[location,0] * Location_LFS[1,HoYindex,location]/100))
                                WSMCap[Hindex + H,0] += int(round(WindCapLoc[location,1] * Location_LFS[1,HoYindex,location]/100))

                                #Temp
                                OnshoreWind_temp    += int(round(WindCapLoc[location,0] * Location_LFS_temp[1,HoYindex,location]/100))
                            else:
                                OffshoreWind   += int(round(WindCapLoc[location,0] * Location_LFS[1,HoYindex,location]/100))
                                WSMCap[Hindex + H,1] += int(round(WindCapLoc[location,1] * Location_LFS[1,HoYindex,location]/100))
                                #Temp
                                OffshoreWind_temp   += int(round(WindCapLoc[location,0] * Location_LFS_temp[1,HoYindex,location]/100))

                            Solar              += int(round(SolarCapLoc[location,0] * Location_LFS[0,HoYindex,location]/100))
                            WSMCap[Hindex + H,2]+= int(round(SolarCapLoc[location,1] * Location_LFS[0,HoYindex,location]/100))

                            #Temp
                            Solar_temp              += int(round(SolarCapLoc[location,0] * Location_LFS_temp[0,HoYindex,location]/100))                     
                      
                            if ExpRenAtLoc:
                                renAtLoc[Hindex + H,0,location] = int(round(WindCapLoc[location,0] * Location_LFS[1,HoYindex,location]/100))
                                renAtLoc[Hindex + H,1,location] = int(round(SolarCapLoc[location,0] * Location_LFS[0,HoYindex,location]/100))
                                renAtLoc[Hindex + H,4,location] = int(round(Location_LFS[1,HoYindex,location]))
                                renAtLoc[Hindex + H,5,location] = int(round(Location_LFS[0,HoYindex,location]))                                               
                    else:  
                        OnshoreWind     = int(round(OnshoreWindCap * Country_LFS[2,HoYindex, C]/100))
                        OffshoreWind    = int(round(OffshoreWindCap * Country_LFS[3,HoYindex, C]/100))
#                        OffshoreWind    = 0
                        Solar           = int(round(SolarCap * Country_LFS[1,HoYindex, C]/100))

                        # Temp
                        OnshoreWind_temp     = int(round(OnshoreWindCap * Country_LFS_temp[2,HoYindex, C]/100))
                        OffshoreWind_temp    = int(round(OffshoreWindCap * Country_LFS_temp[3,HoYindex, C]/100))
                        Solar_temp           = int(round(SolarCap * Country_LFS_temp[1,HoYindex, C]/100))
                
                #====================================================================================================================

                #Define the Residual Load   
                if C == 1:
                    importConDE[H + Hindex]   = 1 - min(max((OnshoreWind+OffshoreWind) - 10000,0)*0.00003,0.66)
                ResidualLoad[H + Hindex, C] = Consumption - ROR + EVProfile + HPProfile + DCProfile # excluded Onshore/Offsh/Solar as of 5/10/2023 because we have a negative merit order now for renewables
                # ResidualLoad[H + Hindex, C] = Consumption - OnshoreWind - OffshoreWind - Solar - ROR + EVProfile + HPProfile
                DemandHR[H + Hindex, C,0]   = Consumption
                DemandHR[H + Hindex, C,1]   = Consumption + EVProfile + HPProfile + DCProfile
                DemandHR[H + Hindex, C,2]   = ResidualLoad[H + Hindex, C]

                #====================================================================================================================
                #FLEX DEMAND - Electric Vehicle and Heat Pump Demand
                FlexDemand[C, Tvalue_dayCount, 0] += int(round(EVDemandCap*ElectrificationProfiles[DoW2,M_,H] *EVFlexFactor))
                FlexDemand[C, Tvalue_dayCount, 1] += int(round(heatPumpCap*ElectrificationProfiles[DoW2,M_+12,H]*HPFlexFactor))

                #====================================================================================================================
                # multiplies the daily renewable negative price fractions with the hourly production and stores it in ResGeneration matrix
                # what we end up with is a matrix with fractions of hourly renewable generation that we will later associate with a negative
                # operating cost in the CreateStack module. NOTE: 1=offshore, 2=solar, 3=onshore. Has to be hardcoded because in the plantlist
                # we specify a particular cap_max to match these values. 
                ResGeneration[Hindex + H, C, 0] = (daily_neg_offshore_share * OffshoreWind).astype(np.int32)
                ResGeneration[Hindex + H, C, 1] = (daily_neg_solar_share * Solar).astype(np.int32)
                ResGeneration[Hindex + H, C, 2] = (daily_neg_onshore_share * OnshoreWind).astype(np.int32)

                # For the selected countries store the consumption, ror, EVprofile, HPprofile and renewable generation in the GenTemp Matrix.
                # resgeneration = [Hindex+H, C, 0 1 of 2, bin]
                # plantlist capacity at max corresponderen aan bin nummer
                # pl cap at min corresponderen aan renewable type
                # percentages * productie ipv capaciteit * productie
                # offshore = 1, solar = 2, onshore = 3

                if PriceRegions.ExportMonthly[C] >= 0:
                    CIMonthly = PriceRegions.ExportMonthly[C]
                    GenTemp[Hindex + H, CIMonthly, 0]  = Consumption
                    GenTemp[Hindex + H, CIMonthly, 17] = ROR
                    GenTemp[Hindex + H, CIMonthly, 20] = OnshoreWind
                    GenTemp[Hindex + H, CIMonthly, 21] = OffshoreWind
                    GenTemp[Hindex + H, CIMonthly, 22] = Solar
                    GenTemp[Hindex + H, CIMonthly, 27] = EVProfile
                    GenTemp[Hindex + H, CIMonthly, 28] = HPProfile
                    GenTemp[Hindex + H, CIMonthly, 30] = DCProfile # 30 because 29 is for StorageProduction.

                    # For exporting the replaced data...
                    GenTemp[Hindex + H, CIMonthly, -4] = Consumption_temp
                    GenTemp[Hindex + H, CIMonthly, -3] = OnshoreWind_temp
                    GenTemp[Hindex + H, CIMonthly, -2] = OffshoreWind_temp
                    GenTemp[Hindex + H, CIMonthly, -1] = Solar_temp
                    
                #====================================================================================================================
                if CalculateIntraday:
                    Consumption             = int(round(Demand_LFS[WeekNr, DoW, H, C+nCountries] * DemandGrowth))
                    Consumption_temp        = int(round(Demand_LFS_temp[WeekNr, DoW, H, C+nCountries] * DemandGrowth))
                    if c_year >= 2020 and c_year <=2023 and ApplyCorona:
                            Consumption         *= corona_df[(Tvalue_date - 43831) * 24 + H, C]
                            Consumption_temp    *= corona_df[(Tvalue_date - 43831) * 24 + H, C]
                    if Tvalue_date <= THist:
                        Consumption             = HistoricRLID[Irl, C, 0]
                        Consumption_temp        = 0

#                        OnshoreWind     = HistoricRLID[Irl, C, 1]
#                        Solar           = HistoricRLID[Irl, C, 2]
#                        if Irl < len(IDForecastErrors): 
#                            Consumption     -= IDForecastErrors[Irl,C]
                    else:
                        if PriceRegions.Country[C] == 0:
                            OffshoreWind    = 0
                            OnshoreWind     = 0
                            Solar           = 0

                            # Temp
                            OffshoreWind_temp    = 0
                            OnshoreWind_temp     = 0
                            Solar_temp           = 0

                            for location in range(30):
                                if isOnshore[location]:
                                    OnshoreWind    += int(round(WindCapLoc[location,0] * Location_LFS[3,HoYindex,location]/100))
                                    WSMCap[Hindex + H,3] += int(round(WindCapLoc[location,1] * Location_LFS[3,HoYindex,location]/100))

                                    # Temp
                                    OnshoreWind_temp    += int(round(WindCapLoc[location,0] * Location_LFS_temp[3,HoYindex,location]/100))

                                else:
                                    OffshoreWind   += int(round(WindCapLoc[location,0] * Location_LFS[3,HoYindex,location]/100))
                                    WSMCap[Hindex + H,4] += int(round(WindCapLoc[location,1] * Location_LFS[3,HoYindex,location]/100))

                                    # Temp
                                    OffshoreWind_temp   += int(round(WindCapLoc[location,0] * Location_LFS_temp[3,HoYindex,location]/100))

                                Solar          += int(round(SolarCapLoc[location,0] * Location_LFS[2,HoYindex,location]/100))
                                WSMCap[Hindex + H,5] += int(round(SolarCapLoc[location,1] * Location_LFS[2,HoYindex,location]/100))

                                # Temp
                                Solar_temp          += int(round(SolarCapLoc[location,0] * Location_LFS_temp[2,HoYindex,location]/100))

                                if ExpRenAtLoc:
#                                    renAtLoc[Hindex + H,3,location] = int(round(WindCapLocOff[location] * Location_LFS[3,HoYindex,location]/100))
                                    renAtLoc[Hindex + H,2,location] = int(round(WindCapLoc[location,0] * Location_LFS[3,HoYindex,location]/100))
                                    renAtLoc[Hindex + H,3,location] = int(round(SolarCapLoc[location,0] * Location_LFS[2,HoYindex,location]/100))                                  
                        else:  
                            OnshoreWind     = int(round(OnshoreWindCap * Country_LFS[5,HoYindex, C]/100))
                            OffshoreWind    = int(round(OffshoreWindCap * Country_LFS[6,HoYindex, C]/100))
#                            OffshoreWind    = 0
                            Solar           = int(round(SolarCap * Country_LFS[4,HoYindex, C]/100))

                            # Temp
                            OnshoreWind_temp     = int(round(OnshoreWindCap * Country_LFS_temp[5,HoYindex, C]/100))
                            OffshoreWind_temp    = int(round(OffshoreWindCap * Country_LFS_temp[6,HoYindex, C]/100))
                            Solar_temp           = int(round(SolarCap * Country_LFS_temp[4,HoYindex, C]/100))
                            
                    ResidualLoadID[H + Hindex, C] = Consumption - OnshoreWind - OffshoreWind - Solar - ROR + EVProfile + HPProfile + DCProfile
                    if PriceRegions.ExportMonthly[C] >= 0:
                        CIMonthly = PriceRegions.ExportMonthly[C]
                        GenTempID[Hindex + H, CIMonthly, 0] = Consumption
                        GenTempID[Hindex + H, CIMonthly, 1] = OnshoreWind
                        GenTempID[Hindex + H, CIMonthly, 2] = OffshoreWind
                        GenTempID[Hindex + H, CIMonthly, 3] = Solar

                        # Temp
                        GenTempID[Hindex + H, CIMonthly, -4] = Consumption_temp
                        GenTempID[Hindex + H, CIMonthly, -3] = OnshoreWind_temp
                        GenTempID[Hindex + H, CIMonthly, -2] = OffshoreWind_temp
                        GenTempID[Hindex + H, CIMonthly, -1] = Solar_temp

                    if PriceRegions.ExportMonthly[C] >= 0:
                        CIMonthly = PriceRegions.ExportMonthly[C]
                        if ResidualLoad[H + Hindex, C] > ResidualLoad[H + Hindex -1, C]:
                            DARampUp[Mindex2[H + Hindex],CIMonthly, nFuels +3] += ResidualLoad[H + Hindex, C] - ResidualLoad[H + Hindex -1, C]
                        else:
                            DARampDown[Mindex2[H + Hindex],CIMonthly, nFuels +3] -= ResidualLoad[H + Hindex, C] - ResidualLoad[H + Hindex -1, C]
                           
                        if ResidualLoad[H + Hindex, C] < ResidualLoadID[H + Hindex, C]:
                            IDRampUp[Mindex2[H + Hindex],CIMonthly, nFuels +3] += ResidualLoadID[H + Hindex, C] - ResidualLoad[H + Hindex, C]
                        else:
                            IDRampDown[Mindex2[H + Hindex],CIMonthly, nFuels +3] -= ResidualLoadID[H + Hindex, C] - ResidualLoad[H + Hindex, C]

                #====================================================================================================================
    
    #Subtracting the Residual load further by Exogeneous flows.
    ResidualLoad -= ExoFlows
    if CalculateIntraday: ResidualLoadID -= ExoFlows
    
    return WSMCap, temperature, FlexDemand, importConDE, GenTemp, GenTempID, CHPGeneration, ResidualLoad, ExoFlows,NameExoFlow, ResidualLoadID, DARampUp, DARampDown, IDRampUp, IDRampDown, Yr, renAtLoc, Cluster, DemandHR, PeakDummy, ResGeneration