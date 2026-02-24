import vlc
from time import sleep
import readchar as rc
from rich.live import Live
from rich.panel import Panel
from multiprocessing import Process, Queue
from functools import partial
import math

def _player(io_ipc:Queue, interface_ipc: Queue):
    player:vlc.MediaPlayer = vlc.MediaPlayer(r"assets\audio\Guspire & NUVILICES - Swan (Official Video).mp3")
    player.play()
    
    five_seconds = 5000
    volume_quanta = 5
    
    commands = {
        "a": lambda: player.set_time(player.get_time() - five_seconds),
        "d": lambda: player.set_time(player.get_time() + five_seconds),
        "p": lambda: player.set_pause(True if player.get_state() == vlc.State.Playing else False),
        "m": lambda: player.audio_set_volume(player.audio_get_volume() + volume_quanta),
        "n": lambda: player.audio_set_volume( player.audio_get_volume() - volume_quanta)
    }
    
    while True:
        try: 
            key = io_ipc.get_nowait()
        except:
            key = None
            
        if key in commands:
            commands[key]()

        sleep(0.1)
        interface_ipc.put(player.get_time())

def input(io_ipc:Queue):
    while True:
        key = rc.readkey()
        
        io_ipc.put(key)

def convert_to_standard(value_ms:int) -> str:
    result = value_ms / 60000
    
    minutes = math.floor(result)
    seconds = math.floor(math.modf(result)[0] * 60)
    
    return f"{minutes if minutes >= 10 else f"0{minutes}"}:{seconds if seconds >= 10 else f"0{seconds}"}"

def generate_layout(name:str, total_sec:int, progress_sec:int = "00:00") -> Panel:
    string = f"<--- (A) Now playing [purple]{name}[/purple]... [yellow]{progress_sec}/{total_sec}[/yellow] (B) --->"
    
    return Panel(string, title="Playback")
    
    

def interface(total: int, interface_ipc:Queue):
    with Live(generate_layout("Guspire & NUVILICES - Swan (Official Video)", convert_to_standard(total))) as live:
        while True:
            live.update(generate_layout("Guspire & NUVILICES - Swan (Official Video)", total_sec=convert_to_standard(total), progress_sec=convert_to_standard(interface_ipc.get())))
        

if __name__ == "__main__":
    io_ipc = Queue()
    interface_ipc = Queue()
    pseudo_player: vlc.MediaPlayer = vlc.MediaPlayer(r"assets\audio\Guspire & NUVILICES - Swan (Official Video).mp3")
    sleep(0.2)
    
    player_process = Process(target=_player, args=(io_ipc, interface_ipc))
    input_process = Process(target=input, args=(io_ipc,))
    
    player_process.start()
    input_process.start()
    
    media: vlc.Media = pseudo_player.get_media()
    media.parse()
    
    interface(media.get_duration(), interface_ipc)

        
        
        
        
        
        