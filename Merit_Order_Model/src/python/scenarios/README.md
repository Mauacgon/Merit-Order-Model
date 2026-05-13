# powerbi_scenarios

Module that reads in the hourly/monthly reports exported by the Merit Order Model and converts the data to useful PowerBI datasets.

## Guide

Both the MOM inputs and outputs are stored in the instances of the ```ScenarioOutputs``` and ```ScenarioInputs``` classes. 

These instances are then passed on to several different classes such as the ```MonthlyGeneration``` class which then generates a panel data set which can be saved as a .csv file and imported in Power BI to create dashboards.

Most classes and functions contain some documentation which should give an impression as to how to use them.

### Example
```python
from scenarios.outputs import ScenarioOutputs, MonthlyGeneration

output_path = "scenarios/sample_data/MOM/Prod_Base Case/2022/11/03/20221104010011/Model Outputs/Scenario 4/Summary Outputs"
# ScenarioOutputs instance
scenario_outputs = ScenarioOutputs(output_path)
# Pass ScenarioOutputs instance to MonthlyGeneration class
monthly_generation = MonthlyGeneration(scenario_outputs) 
```

```
>>> monthly_generation
      VALUEDATETIME   Scenario Country          Fuel  Generation
0        2021-01-01  Base Case      FR  Onshore Wind      4916.0
1        2021-02-01  Base Case      FR  Onshore Wind      5427.0
2        2021-03-01  Base Case      FR  Onshore Wind      4421.0
3        2021-04-01  Base Case      FR  Onshore Wind      4292.0
4        2021-05-01  Base Case      FR  Onshore Wind      5461.0
...             ...        ...     ...           ...         ...
19651    2026-08-01  Base Case      NO       Storage         0.0
19652    2026-09-01  Base Case      NO       Storage         0.0
19653    2026-10-01  Base Case      NO       Storage         0.0
19654    2026-11-01  Base Case      NO       Storage         0.0
19655    2026-12-01  Base Case      NO       Storage         0.0
```

## Running locally
In order to run this locally simply clone the MOM repo and make sure to set the working directory to ```src/python``` or adjust the module imports and sample data directories accordingly.