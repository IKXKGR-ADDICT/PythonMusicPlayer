from rich.live import Live
from rich.panel import Panel
from rich.layout import Layout
from rich.table import Table
from readchar import readkey

#ranges 0-29 and 0-7

def build_layout(specs:dict) -> Layout:
    left_table = Table()
    
    left_table.add_column("Name")
    left_table.add_column("Duration")
    
    left_data = [
        ("Track_A1", "213"),
        ("Track_B7", "189"),
        ("Track_C3", "254"),
        ("Track_D9", "301"),
        ("Track_E4", "176"),
        ("Track_F2", "222"),
        ("Track_G8", "205"),
        ("Track_H6", "248"),
        ("Track_I5", "193"),
        ("Track_J0", "267"),
        ("Track_K3", "284"),
        ("Track_L1", "159"),
        ("Track_M7", "312"),
        ("Track_N2", "231"),
        ("Track_O9", "198"),
        ("Track_P4", "275"),
        ("Track_Q6", "241"),
        ("Track_R8", "263"),
        ("Track_S5", "187"),
        ("Track_T2", "296"),
        ("Track_U1", "214"),
        ("Track_V7", "178"),
        ("Track_W3", "249"),
        ("Track_X6", "221"),
        ("Track_Y8", "305"),
        ("Track_Z4", "192"),
        ("Track_AA2", "268"),
        ("Track_BB5", "236"),
        ("Track_CC9", "281"),
        ("Track_DD1", "207")
    ]
    
    count = 0
    for name, duration in left_data:
        if count == specs["left_pointer"]:
            left_table.add_row(f"[yellow]{name}[/yellow]", f"[yellow]{duration}[/yellow]")
        else:
            left_table.add_row(name, duration)
        count += 1
    
    right_table = Table()
    
    right_table.add_column("Name")
    right_table.add_column("Duration")
    
    right_data = [
        ("Queue_01", "213"),
        ("Queue_02", "189"),
        ("Queue_03", "254"),
        ("Queue_04", "301"),
        ("Queue_05", "176"),
        ("Queue_06", "222"),
        ("Queue_07", "205"),
        ("Queue_08", "248")
    ]
    
    count = 0
    for name, duration in right_data:
        if count == specs["right_pointer"]:
            right_table.add_row(f"[yellow]{name}[/yellow]", f"[yellow]{duration}[/yellow]")
        else: 
            right_table.add_row(name, duration)
        count += 1
    
    
    left = Panel(left_table, title="Songs")
    right = Panel(right_table, title="Queue")
    
    layout = Layout()
    
    layout.split_row(
        Layout(left, name="left"),
        Layout(name="right")
    )
    
    layout["right"].split_column(
        Layout(Panel("Now playing blah blah", height=3), name="right_top"),
        Layout(right, name="right_bottom")
    )
    
    return layout

def anchor(value, lower, upper):
    if value >= lower and value <= upper:
        return value
    
    return lower if value > upper else upper

def run():
    specs = {"left_pointer": 0, "right_pointer": 0}
    
    
    with Live(build_layout(specs), auto_refresh=False) as live:
        while True:
            key = readkey()
            
            if key == "w":
                specs["left_pointer"] -= 1
            elif key == "s":
                specs["left_pointer"] += 1
            elif key == "i":
                specs["right_pointer"] -= 1
            elif key == "k":
                specs["right_pointer"] += 1
    
    
            specs["left_pointer"] = anchor(specs["left_pointer"], 0, 29)
            specs["right_pointer"] = anchor(specs["right_pointer"], 0, 7)
            
            
            live.update(build_layout(specs))
            live.refresh()

if __name__ == "__main__":
    run()
            
            
            
        
        
        
        
    