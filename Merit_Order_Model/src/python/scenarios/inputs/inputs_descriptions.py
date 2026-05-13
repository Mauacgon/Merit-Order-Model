from scenarios.inputs import ScenarioInputs


class ScenarioDescriptions:
    """Class to extract scenario descriptions."""

    def __init__(self, scenario: ScenarioInputs):
        self.scenario = scenario

    def get_scenario_descriptions(self):
        df = self.scenario.scenario_description.copy()
        df["Scenario"] = df["Scenario"].str.title()
        return df
