from rich.live import Live
from rich.table import Table
from rich.layout import Layout
from rich.panel import Panel
from rich.align import Align
from multiprocessing import Process, Queue
from rich.console import Console as PreConsole
from enums import Mode
from random import randint
from time import sleep
import readchar as rc
import os
import vlc
import hashlib
from exceptions import InvalidFile, InvalidParameters, MissingMedia
from pathlib import Path
from configparser import ConfigParser
import rich.box as box

class Console(PreConsole):
    def clear():
        os.system("cls")

class Config:
    def __init__(self, path: str):
        self.config = ConfigParser()
        
        read_files = self.config.read(path)
        if not read_files:
            raise FileNotFoundError
    
    def get(self, section:str, value:str):
        return self.config.get(section, value)

class Track:
    formats = [".mp3", ".ogg", ".wav"]
    
    def __init__(self, path:str|Path, description:str = None):
        for format in self.formats:
            if format in path.name:
                break
            raise InvalidFile
        
        _path = Path(path) if isinstance(path, Path) else path

        self.path = _path.resolve()
        self.path_str = self.path.as_posix()
        self.name = path.name
        self.id = hashlib.sha1(self.path.resolve().as_posix().encode()).hexdigest()[:16]
        self.description = description
        
        self.media: vlc.Media = None
        self.length: int = None

    def __repr__(self):
        return self.name
    
    def get_media(self) -> vlc.Media:
        "Note: The media is already parsed. Call get_length to get the length of the track"
        
        if self.media:
            return self.media
        
        self.media = vlc.Instance.media_new(self.path_str)
        self.media.parse()
        
        return self.media

    def get_length(self):
        if not self.media:
            raise MissingMedia
        
        if self.length:
            return self.length
        
        self.length = self.media.get_duration()
        
    def get_id(self):
        return self.id
    
    def get_name(self, format:bool = False):
        result = self.name.replace(".mp3", "")
        
        if len(result) > 50 and format:
            result = result[:47] + "..."
        
        return result
    
class Playlist:
    def __init__(self, name:str = "", playlist:list[Track] = [], description:str = ""):
        self.name = name
        self.playlist = [] or playlist
        self.number_of_tracks = len(self.playlist)
        self.description = description
    
    def __iter__(self, index:int):
        return self.playlist[index]
    
    def add(self, track:Track):
        self.playlist.append(track)
    
    def remove(self, index: int):
        del self.playlist[index]
    
    def get(self):
        return self.playlist

class PlayerQueue(Playlist):
    def __init__(self, playlist: list[Track] = []):
        super().__init__(playlist=playlist)
        
        self.name = "queue"
        self.mode = Mode.SEQUENCE
        self.mode_actions = self.__init_mode_actions()
        
        self.pointer = 0
        self.max = self.number_of_tracks - 1
    
    def __init_mode_actions(self):
        result = {
            Mode.SEQUENCE: lambda value, max: value + 1 if (value + 1) <= max else -1,
            Mode.LOOP_SINGLE: lambda value, _: value,
            Mode.LOOP_ALL: lambda value, max: value + 1 if (value + 1) <= max else 0,
            Mode.SHUFFLE: lambda _, max: randint(0, max)
        }
        
        return result
    
    def set_mode(self, mode):
        self.mode = mode
        
    def current(self):
        return self.playlist[self.pointer]
    
    def next(self) -> Track:
        "Shifts the queue pointer and returns the track needed to be played"
        
        self.pointer = self.mode_actions[self.mode](self.pointer, self.max)
        return self.playlist[self.pointer]
    
    def select(self, index: int):
        self.pointer = index if index <= max and index >= 0 else 0
        return self.playlist[self.pointer]

class Player(Process):
    def __init__(self, io_player_ipc: Queue, interface_player_ipc: Queue, player_interface_ipc: Queue):
        super().__init__()
        
        self.queue = PlayerQueue()
        self.player: vlc.MediaPlayer = vlc.MediaPlayer()
        self.io_ipc = io_player_ipc
        self.interface_player_ipc = interface_player_ipc
        self.player_interface_ipc = player_interface_ipc
        
        self.five_seconds = 1000 * 5
        self.volume_quanta = 5
    
    def __init_context_action(self):
        result = {
        "a": lambda: self.player.set_time(self.player.get_time() - self.five_seconds),
        "d": lambda: self.player.set_time(self.player.get_time() + self.five_seconds),
        "p": lambda: self.player.set_pause(True if self.player.get_state() == vlc.State.Playing else False),
        "m": lambda: self.player.audio_set_volume(self.player.audio_get_volume() + self.volume_quanta),
        "n": lambda: self.player.audio_set_volume(self.player.audio_get_volume() - self.volume_quanta)
    }
    
    def run(self):
        while True:
            player_state = self.player.get_state()
            
            if player_state == vlc.State.NothingSpecial or player_state == vlc.State.Ended:
                current_track = self.queue.next()
                media = current_track.get_media()
                
                self.player_interface_ipc.put(("track", current_track.get_name()))
                self.player_interface_ipc.put(("total_time", current_track.get_length()))
                
                self.player.set_media(media)
                self.player.play()
            
            self.player_interface_ipc.put("current_time", self.player.get_time())
            self.player_interface_ipc.put("state", self.player.get_state())
                
class Database:
    def __init__(self, track:Track = None, folder: Path = None, track_path: Path = None):
        self.tracks: dict[str, Track] = {}
        self.playlists: dict[str, list[tuple]] = {}
    
    def add_track(self, track: Track = None, path:Path = None):
        if not (track or path):
            raise InvalidParameters
        
        _track = track or Track(Path)
        self.tracks[_track.get_id()] = _track
    
    def add_folder(self, folder: str):
        directory = Path(folder)
        
        files = [path for path in directory.iterdir() if path.is_file()]
        
        for path in files:
            track = Track(path)
            self.tracks[track.get_id()] = track
    
    def get_interface_data(self):
        result = []
        
        for track in self.tracks.values():
            result.append((track.get_name(format=True),))
        
        return result

class Interface:
    def __init__(self):
        self.player_data = {
            "track": "<No track loaded>",
            "state": vlc.State.Ended,
            "current_time": "00:00",
            "total_time": "00:00"
        }
        
        self.playlist_data = {
            "playlist": [("...",)],
            "queue": [("...",)] 
        }
        
        self.pointer_data = {
            "playlist": 0,
            "queue": 0
        }
    
    def set_playlist_data(self, playlist: str, data: list[tuple]):
        self.playlist_data[playlist] = data
    
    def color(self, text, color):
        return f"[{color}]{text}[/{color}]"
    
    def build_layout(self, player_data: dict, playlist_data: dict[str, list[tuple[str]]], pointer_data:dict = None) -> Layout:
        playlist_table = Table(box=None, show_header=False)
        playlist_table.add_column("Name")
        
        for name, in playlist_data["playlist"]:
            playlist_table.add_row(name)
        
        queue_table = Table(box=None, show_header=False)
        queue_table.add_column("Name")
        

        for name, in playlist_data["queue"]:
            queue_table.add_row(name)

        
        playback_str = "<<<(A)" + " "*3 + f"Now Playing: {self.color(player_data["track"], "green" if player_data["state"] == vlc.State.Playing else "red")}" + " "*3 + "(D)>>>" + "\n"
        
        #Align all renderables
        playlist_table = Align.center(playlist_table)
        queue_table = Align.center(queue_table)
        playback_str = Align.center(playback_str, vertical="middle")
        
        #Panelize
        playlist_panel = Panel(playlist_table, title="Playlist")
        queue_panel = Panel(queue_table, title="Queue")
        playback_panel = Panel(playback_str, title="Playback")
        
        #Build Layout
        layout = Layout()
        
        layout.split_row(
            Layout(playlist_panel, name="playlist"),
            Layout(name="playback/queue")
        )
        
        layout["playback/queue"].split_column(
            Layout(playback_panel, name="playback"),
            Layout(queue_panel, name="queue")
        )
        
        return layout
    
    def run(self, io_interface_ipc: Queue=None, player_interface_ipc: Queue=None):
        with Live() as live:
            while True:
                sleep(1)
                live.update(self.build_layout(player_data=self.player_data, playlist_data=self.playlist_data))
        
class Manager:
    def __init__(self):
        self.database = Database()
        self.config = Config("assets/config/config.cfg")
        
        self.io_interface_ipc = Queue()
        self.player_inteface_ipc = Queue()
        self.io_player_ipc = Queue()
        self.interface_player_ipc = Queue()
        
        self.interface = Interface()
        self.player = Player(io_player_ipc=self.io_player_ipc, interface_player_ipc=self.io_player_ipc, player_interface_ipc=self.player_inteface_ipc)
        
        self.database.add_folder("assets/audio")
         
    def __load_database(self):
        pass

    def run(self):
        self.interface.set_playlist_data("playlist", self.database.get_interface_data())
        
        self.interface.run()