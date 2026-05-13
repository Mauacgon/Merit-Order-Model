import pandas as pd
import ipywidgets as widgets
from IPython.display import display, clear_output

# Step 1: Load the CSV file
df = pd.read_csv("/dbfs/mnt/silver/MOM/Short-Term/Model Inputs/NTCForecast.csv", delimiter=';')

# Step 2: UI elements
interconnectors = df.columns[1:]  # assuming first column is datetime
ic_selector = widgets.Dropdown(options=interconnectors, description='Connector:')

# 24-hour input rows with labels
hour_inputs = []
rows = []
for h in range(24):
    label = widgets.Label(f"{h:02d}:00", layout=widgets.Layout(width='50px'))
    input_box = widgets.BoundedIntText(value=0, min=0, max=10000, layout=widgets.Layout(width='100px'))
    hour_inputs.append(input_box)
    rows.append(widgets.HBox([label, input_box]))

# Quick fill widgets
quick_fill_box = widgets.BoundedIntText(value=0, min=0, max=10000, description='Set all to:', layout=widgets.Layout(width='200px'))
quick_fill_button = widgets.Button(description='Fill All', button_style='warning')

# Load from DF button
load_current_button = widgets.Button(description='Load Current Values', button_style='info')

# Action buttons
apply_button = widgets.Button(description='Apply Pattern', button_style='success')
export_button = widgets.Button(description='Export CSV', button_style='primary')

# Output area
output = widgets.Output()

# Step 3: Button functionality
def on_quick_fill(b):
    value = quick_fill_box.value
    for inp in hour_inputs:
        inp.value = value

def on_load_current(b):
    selected_col = ic_selector.value
    # Get first 24 values (first day) from the selected column
    if selected_col in df.columns:
        values = df[selected_col].dropna().values[:24]
        for i in range(min(24, len(values))):
            hour_inputs[i].value = int(values[i]) if pd.notna(values[i]) else 0
        with output:
            clear_output()
            print(f"📥 Loaded first 24 values from '{selected_col}' into input boxes.")

def on_apply_clicked(b):
    selected_col = ic_selector.value
    pattern = [inp.value for inp in hour_inputs]
    total_hours = len(df)
    repeated_pattern = pattern * (total_hours // 24)
    df[selected_col] = repeated_pattern[:total_hours]
    with output:
        clear_output()
        print(f"✔️ Applied pattern to column: {selected_col}")
        display(df[[selected_col]].head(48))

def on_export_clicked(b):
    df.to_csv("/dbfs/mnt/silver/MOM/Short-Term/Model Inputs/NTCForecast.csv", sep=';', index=False)
    with output:
        print("📁 CSV exported as 'forecast_edited.csv'")

# Step 4: Bind buttons
quick_fill_button.on_click(on_quick_fill)
load_current_button.on_click(on_load_current)
apply_button.on_click(on_apply_clicked)
export_button.on_click(on_export_clicked)

# Step 5: Display UI
display(ic_selector)
display(widgets.Label("Enter 24-hour pattern:"))
display(widgets.HBox([quick_fill_box, quick_fill_button, load_current_button]))
display(widgets.VBox(rows))
display(apply_button, export_button, output)
