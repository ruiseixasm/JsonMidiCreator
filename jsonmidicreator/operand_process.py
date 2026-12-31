'''
JsonMidiCreator - Json Midi Creator is intended to be used
in conjugation with the Json Midi Player to Play composed Elements
Original Copyright (c) 2024 Rui Seixas Monteiro. All right reserved.
This library is free software; you can redistribute it and/or
modify it under the terms of the GNU Lesser General Public
License as published by the Free Software Foundation; either
version 2.1 of the License, or (at your option) any later version.
This library is distributed in the hope that it will be useful,
but WITHOUT ANY WARRANTY; without even the implied warranty of
MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the GNU
Lesser General Public License for more details.
https://github.com/ruiseixasm/JsonMidiCreator
https://github.com/ruiseixasm/JsonMidiPlayer
'''
# Example using typing.Union (compatible with Python < 3.10)
from typing import Union, TypeVar, TYPE_CHECKING, Type, Callable, List, Tuple, Optional, Any, Generic
from typing import Self

from fractions import Fraction
import json
import enum
import math
# Json Midi Creator Libraries
from . import creator as c
from . import operand as o

from . import operand_label as ol
from . import operand_data as od
from . import operand_unit as ou
from . import operand_rational as ra
from . import operand_generic as og
from . import operand_element as oe
from . import operand_container as oc
from . import operand_frame as of
from . import operand_chaos as ch
from . import operand_tamer as ot
from . import operand_transformation as tr



class Process(o.Operand):
    """`Process`

    A `Process` is target to an `Element` or a `Clip` which result in a output of their data.
    """
    def process(self, operand: o.T) -> o.T:
        return operand  # No copy

    def __rrshift__(self, operand: o.T) -> o.T:
        return self.process(operand)   # No copy (read-only) !



class Save(Process):
    """`Process -> Save`

    Saves all parameters' `Serialization` of a given `Operand` into a file.

    Parameters
    ----------
    None, str() : The filename of the Operand's serialization data.
    False, bool() : Include the global settings.
    """
    def __init__(self, filename: str | None = None, include_settings = False):
        super().__init__()
        self.filename = filename
        self.include_settings = include_settings


    def process(self, operand: o.T) -> o.T:
        if isinstance(operand, o.Operand):
            file_path: str = self.filename
            if not isinstance(file_path, str):
                if isinstance(operand, oc.Composition):
                    file_path = operand.composition_filename() + "_save.json"
                else:
                    file_path = "json/_Save_jsonMidiCreator.json"
            else: # Folder is just a prefix
                file_path = file_path
            c.saveJsonMidiCreator(operand.getSerialization(), file_path, self.include_settings)
            return operand
        return super().__rrshift__(operand)



class Export(Process):
    """`Process -> Export`

    Exports a file playable by the `JsonMidiPlayer` program.

    Parameters
    ----------
    None, str() : The filename of the JsonMidiPlayer playable file.
    """
    def __init__(self, filename: str | None = None):
        super().__init__()
        self.filename = filename


    def process(self, operand: o.T) -> o.T:
        match operand:
            case oc.Composition():
                if operand._items:
                    file_path: str = self.filename
                    if not isinstance(file_path, str):
                        file_path = operand.composition_filename() + "_export.json"
                    else: # Folder is just a prefix
                        file_path = file_path
                    composition_length: ra.Length = operand % ra.Length()
                    composition_length_beats: Fraction = composition_length._rational   # Implicit rounding
                    clocking: dict[str, list] = og.settings.getPlaylistClocking(composition_length_beats)
                    talkie: dict[str, list] = og.settings.getPlaylistTalkie()
                    playlist: list[dict] = operand.getPlaylist()
                    c.exportJsonMidiPlay(clocking, talkie, playlist, file_path)
                else:
                    print(f"Warning: Trying to export an **empty** list!")
                return operand
            case oe.Element():
                if not isinstance(file_path, str):
                    file_path = "json/_Export_jsonMidiPlayer.json"
                clocking: dict[str, list] = og.settings.getPlaylistClocking()
                talkie: dict[str, list] = og.settings.getPlaylistTalkie()
                playlist: list[dict] = operand.getPlaylist()
                c.exportJsonMidiPlay(clocking, talkie, playlist, file_path)
                return operand
            case _:
                return super().__rrshift__(operand)



class Render(Process):
    """`Process -> Render`

    Renders a midi file playable by any Midi player.

    Parameters
    ----------
    None, str() : The filename of the Midi playable file.
    """
    def __init__(self, filename: str | None = None):
        super().__init__()
        self.filename = filename


    def process(self, operand: o.T) -> o.T:
        # filepath and filename
        file_path: str = self.filename
        if not isinstance(file_path, str):
            if isinstance(operand, oc.Composition):
                file_path = operand.composition_filename() + "_render.mid"
            else:
                file_path = "midi/_MidiExport_song.mid"
        else: # Folder is just a prefix
            file_path = file_path
        # Rendering of the midi file
        match operand:
            case oc.Composition():
                composition_length: ra.Length = operand % ra.Length()
                composition_length_beats: int = composition_length % int()  # Always an integer
                clocking = og.settings.getMidilistClocking()
                midilist = operand.getMidilist()
                beats_per_measure: int = operand._get_time_signature()._top
                c.renderMidiFile(composition_length_beats, clocking, midilist, file_path, beats_per_measure)
                return operand
            case oe.Element():
                clocking = og.settings.getMidilistClocking()
                c.renderMidiFile(0, clocking, operand.getMidilist(), file_path)
                return operand
            case od.Line():
                line_clip = oc.Clip(operand)
                self.__rrshift__(line_clip)
            case str():
                line = od.Line(operand)
                self.__rrshift__(line)
        return super().__rrshift__(operand)



# Define ANSI escape codes for colors
RED = "\033[91m"
RESET = "\033[0m"
        
try:
    # pip install matplotlib
    import matplotlib as mpl
    import matplotlib.pyplot as plt
    from matplotlib.backend_bases import MouseEvent
    from matplotlib.widgets import Button
    import matplotlib.patheffects as patheffects
except ImportError:
    print(f"{RED}Error: The 'matplotlib.pyplot' library is not installed.{RESET}")
    print("Please install it by running 'pip install matplotlib'.")
try:
    # pip install numpy
    import numpy as np
except ImportError:
    print(f"{RED}Error: The 'numpy' library is not installed.{RESET}")
    print("Please install it by running 'pip install numpy'.")



class Plot(Process):
    """`Process -> Plot`

    Plots the `Composition` content, Notes or the `Automation` if existent.

    Notes
    -----
    - The plotted `T` marks the Tonic Key of the Key Signature with the respective Sharps(#) or Flats(b)
    on the Y-axis, and they concern the immediate following Measures;
    - The Notes' Sharps and Flats plotted concern the Key Signature being used and NOT necessarily
    the Major Scale, in other words, they concern the `Degree` and NOT the `Key`.
        
    Args
    ----
    transformation (Transformation): A Transformation which the 'n' button triggers.
    title (str): A title to give to the chart in order to identify it.
    block (bool): Suspends the program until the chart is closed.
    composition (Composition): A composition to be played together with the plotted one.
    by_channel (bool): Allows the visualization in a Drum Machine alike instead of by Pitch.
    """
    def __init__(self,
                 transformation: tr.Transformation = None,
                 title: str | None = None,
                 block: bool = True,
                 composition: Optional['oc.Composition'] = None,
                 by_channel: bool = False):
        super().__init__()
        self.transformation = transformation
        self.title = title
        self.block = block
        self.composition = composition
        self.by_channel = by_channel

        self._compositions: list[oc.Composition] = []
        self._plot_lists: list[list] = []
        self._plot_checksums: list[str] = []
        self._iteration_index: int = 0


    def process(self, operand: o.T) -> 'oc.Composition':
        match operand:
            case oc.Composition():
                return self.plot_composition(operand)
            case oe.Element():
                element_clip = oc.Clip()
                element_clip += operand
                return self.__rrshift__(element_clip)
            case od.Line():
                line_clip = oc.Clip(operand)
                return self.__rrshift__(line_clip)
            case str():
                line = od.Line(operand)
                self.__rrshift__(line)
            case og.Scale():
                og.Scale.plot(self.block, operand % list())
            case ou.KeySignature():
                og.Scale.plot(self.block, operand % list(), operand % ou.Key(), operand % str())
        return operand


    _channel_colors = (
        "#4CAF50",  # Green (starting point)    01
        "#2196F3",  # Blue                      02
        "#2B184D",  # Deep Purple               03
        "#9C27B0",  # Purple                    04
        "#FFEB3B",  # Bright Yellow             05
        "#FF9800",  # Amber                     06
        "#E91E63",  # Pink                      07
        "#00BCD4",  # Cyan                      08
        "#C7E99B",  # Light Green               09
        "#4A5ED3",  # Indigo                    10
        "#FF5722",  # Orange                    11
        "#FFC107",  # Gold                      12
        "#FF5252",  # Light Red                 13
        "#CDDC39",  # Lime                      14
        "#03A9F4",  # Light Blue                15
        "#FF4081",  # Hot Pink                  16
    )

    _white_key_heigh: float = 1.0
    _black_key_heigh: float = 1.0
    _b3_key_heigh: float = 1.0
    _c4_key_heigh: float = 1.0
    _octave_heigh: float = 7 * _white_key_heigh + 5 * _black_key_heigh
    _white_above_black_heigh: float = _white_key_heigh - _black_key_heigh
    _previous_black_keys: tuple[int] = (0, 0, 1, 1, 2, 2, 2, 3, 3, 4, 4, 5)

    @staticmethod
    def _pitch_to_y(pitch: float) -> float:
        y: float = 0.0
        pitch_int: int = int(pitch)
        octaves: int = pitch_int // 12
        y += octaves * oc.Composition._octave_heigh
        if pitch_int > 59:
            y += oc.Composition._b3_key_heigh - oc.Composition._white_key_heigh
            if pitch_int > 60:
                y += oc.Composition._c4_key_heigh - oc.Composition._white_key_heigh
        pitch_octave: int = pitch_int % 12
        y += pitch_octave * oc.Composition._white_key_heigh
        y -= oc.Composition._previous_black_keys[pitch_octave] * oc.Composition._white_above_black_heigh
        key_float: float = pitch - pitch_int
        key_heigh: float = oc.Composition._white_key_heigh
        if pitch_int == 59:
            key_heigh = oc.Composition._b3_key_heigh
        elif pitch_int == 60:
            key_heigh = oc.Composition._c4_key_heigh
        elif o.is_black_key(pitch_int):
            key_heigh = oc.Composition._black_key_heigh
        y += key_heigh * key_float
        return y


    def _get_chart_title(self, checksum_str: str, beats_per_measure: Fraction) -> str:
        """Build the chart title for the current composition."""

        composition = self._compositions[self._iteration_index]

        chart_title: str = (
            f"{self.title} - " if self.title else ""
        ) + composition.__class__.__name__

        if isinstance(composition, oc.Part):
            chart_title += " - "
        else:
            position_beat: int = int(composition._position_beats)
            chart_title += f" at {position_beat} Beat - "

        if isinstance(composition, oc.Clip) and composition.is_masked():
            chart_title += "Masked - "

        if isinstance(self.transformation, tr.Transformation):
            chart_title += (
                f"Iteration {self._iteration_index} "
                f"of {len(self._compositions) - 1} - "
            )

        chart_title += f"({checksum_str})"

        return chart_title


    def _plot_elements(self):
        """
        The method that does the heavy work of plotting
        """
        # The plotting is managed by the single and original Composition.
        plotlist: list[dict] = self._plot_lists[self._iteration_index]
        composition: oc.Composition = self._compositions[self._iteration_index]
        length_beats: int = composition.playable_length() % ra.Beats() % int()
        time_signature = composition._get_time_signature()
        if time_signature is None:
            time_signature = og.settings._time_signature
        checksum_str: str = self._plot_checksums[self._iteration_index]

        self._ax.clear()

        beats_per_measure: Fraction = time_signature % ra.BeatsPerMeasure() % Fraction()
        quantization_beats: Fraction = og.settings._quantization    # Quantization is a Beats value already
        steps_per_measure: Fraction = beats_per_measure / quantization_beats

        chart_title: str = self._get_chart_title(checksum_str, beats_per_measure)
        self._ax.set_title(chart_title)

        # Horizontal X-Axis, Time related (COMMON)

        composition_tempo: float = 120.0    # JUST TO MAKE SURE IT WORKS
        if og.settings._tempos:
            composition_tempo = og.settings._tempos[0] % float()

        # # 1. Disable autoscaling and force limits
        # self._ax.set_autoscalex_on(False)
        # current_min, current_max = self._ax.get_xlim()
        # self._ax.set_xlim(current_min, current_max * 1.03)
        self._ax.margins(x=0)  # Ensures NO extra padding is added on the x-axis

        # # By default it's 1 Measure long
        # last_position: Fraction = beats_per_measure
        # last_position_measures: Fraction = last_position / beats_per_measure
        # last_position_measure: int = int(last_position / beats_per_measure)
        # if last_position_measure != last_position_measures:
        #     last_position_measure += 1

        # No content assumed
        last_position: Fraction = Fraction(0)   # No content assumed
        last_position_measures: Fraction = last_position
        last_position_measure: int = 0


        note_plotlist: list[dict] = [ element_dict["note"] for element_dict in plotlist if "note" in element_dict ]
        trigger_plotlist: list[dict] = [ element_dict["trigger"] for element_dict in plotlist if "trigger" in element_dict ]
        rest_plotlist: list[dict] = [ element_dict["rest"] for element_dict in plotlist if "rest" in element_dict ]
        automation_plotlist: list[dict] = [ element_dict["automation"] for element_dict in plotlist if "automation" in element_dict ]

                    
        # Plot Notes
        if note_plotlist:

            # As Channels (Drums)
            if self.by_channel:
                self._ax.set_ylabel("Channels")

                # Set MIDI channel ticks with Middle C in bold
                self._ax.set_yticks(range(17))  # Needs to accommodate all labels, so, it's 17
                self._ax.tick_params(axis='y', which='both', length=0)
                y_labels = ['R'] + [
                    channel_0 + 1 for channel_0 in range(16)
                ]
                self._ax.set_yticklabels(y_labels, fontsize=7, fontweight='bold')
                self._ax.set_ylim(0 - 0.5, 16 + 0.5)  # Ensure all channels fit

                # Where the corner Coordinates are defined
                self._ax.format_coord = lambda x, y: (
                    f"Time = {int(x / composition_tempo * 60 // 60)}'"
                    f"{int(x / composition_tempo * 60 % 60)}''"
                    f"{int(x / composition_tempo * 60_000 % 1000)}ms, "
                    f"Measure = {int(x / beats_per_measure)}, "
                    f"Beat = {int(x % beats_per_measure)}, "
                    f"Step = {int(x / beats_per_measure * steps_per_measure % steps_per_measure)}, "
                    f"Channel = {round(y)}"
                )

                # Shade Odd Channels (1 based) VERTICAL AXIS
                for single_note in range(16):
                    if single_note % 2 == 1:
                        self._ax.axhspan(single_note - 0.5, single_note + 0.5, color='lightgray', alpha=0.5)

                # Updates X-Axis data
                last_position = max(note["position_off"] for note in note_plotlist + rest_plotlist)
                last_position_measures = last_position / beats_per_measure
                last_position_measure = int(last_position_measures) # Trims extra length
                if last_position_measure != last_position_measures: # Includes the trimmed length
                    last_position_measure += 1  # Adds only if the end doesn't coincide

                # Plot notes
                for single_note in note_plotlist:
                    note_channel_0: int = single_note["channel"]
                    channel_color = Plot._channel_colors[note_channel_0]

                    bar_hatch: str = ''
                    line_style: str = 'solid'
                    if isinstance(single_note["self"], oe.KeyScale):
                        line_style = 'dashed'
                    elif isinstance(single_note["self"], oe.Rhythm):
                        line_style = 'dotted'
                    edge_color: str = 'black'
                    color_alpha: float = round(0.3 + 0.7 * (single_note["velocity"] / 127) ** 2, 2)

                    if single_note["velocity"] > 127:
                        edge_color = 'red'
                        color_alpha = 1.0
                    elif single_note["velocity"] < 0:
                        edge_color = 'blue'
                        color_alpha = 1.0

                    if single_note["masked"]:
                        color_alpha = 0.2
        
                    if not single_note["enabled"]:
                        edge_color = 'white'
                        color_alpha = 0.25

                    self._ax.barh(y = single_note["channel"] + 1, width = float(single_note["position_off"] - single_note["position_on"]), left = float(single_note["position_on"]), 
                            height=0.3, color=channel_color, hatch=bar_hatch, edgecolor=edge_color, linewidth=1.0, linestyle=line_style, alpha=color_alpha)

                    info: str = ""
                    if single_note["self"]._tied:
                        info += " Tied"
                    self._ax.text(float(single_note["position_on"]), single_note["pitch"] + 0.3, info, ha='left', va='bottom', fontsize=4,
                        color='black',  # Outline color
                        path_effects=[patheffects.withStroke(linewidth=1.0, foreground=channel_color)],
                        alpha=color_alpha)
            
                    if "middle_pitch" in single_note:
                        self._ax.hlines(y=single_note["channel"] + 1, xmin=float(single_note["position_on"]), xmax=float(single_note["position_off"]), 
                                        color='black', linewidth=0.5, alpha=color_alpha)

                # Plot rests
                for single_rest in rest_plotlist:
                    # Available hatch patterns: '/', '\\', '|', '-', '+', 'x', 'o', 'O', '.', '*'
                    color_alpha: float = 1.0
                    if single_rest["masked"]:
                        color_alpha = 0.2
                    self._ax.barh(y = 0.0, width = float(single_rest["position_off"] - single_rest["position_on"]), left = float(single_rest["position_on"]),
                        height=0.30, color='none', hatch='', edgecolor='black', linewidth=1.0, linestyle='solid', alpha = color_alpha)
                                 
            # As Chromatic keys (Notes)
            else:

                self._ax.set_ylabel("Chromatic Keys")
                # Where the corner Coordinates are defined
                self._ax.format_coord = lambda x, y: (
                    f"Position = {round(x, 2)}beats ({int(x / composition_tempo * 60 // 60)}'"
                    f"{int(x / composition_tempo * 60 % 60)}''"
                    f"{int(x / composition_tempo * 60_000 % 1000)}ms), "
                    f"Measure = {int(x / beats_per_measure)}, "
                    f"Beat = {int(x % beats_per_measure)}, "
                    f"Step = {int(x / beats_per_measure * steps_per_measure % steps_per_measure)}, "
                    f"Pitch = {int(y + 0.5)}"
                )

                # Solid line at y = 60 the Middle C
                self._ax.axhline(y=60 - 0.5, color='gray', linestyle='-', linewidth=1.0)

                # Updates X-Axis data
                last_position = max(note["position_off"] for note in note_plotlist + rest_plotlist)
                last_position_measures = last_position / beats_per_measure
                last_position_measure = int(last_position_measures) # Trims extra length
                if last_position_measure != last_position_measures: # Includes the trimmed length
                    last_position_measure += 1  # Adds only if the end doesn't coincide

                # PITCHES VERTICAL AXIS

                # Get pitch range
                min_pitch: int = int(min(note["pitch"] for note in note_plotlist) // 12 * 12)
                max_pitch: int = int(max(note["pitch"] for note in note_plotlist) // 12 * 12 + 12)


                pitch_range: int = max_pitch - min_pitch
                if pitch_range // 12 < 4:   # less than 4 octaves
                    middle_c_reference: int = 60    # middle C pitch
                    extra_octaves_range: int = 4 - pitch_range // 12
                    for _ in range(extra_octaves_range):
                        raised_top: int = max_pitch + 12
                        lowered_bottom: int = min_pitch - 12
                        if abs(raised_top - middle_c_reference) < abs(lowered_bottom - middle_c_reference):
                            max_pitch += 12
                        else:
                            min_pitch -= 12

                # Set MIDI note ticks with Middle C in bold
                self._ax.set_yticks(range(min_pitch, max_pitch + 1))
                self._ax.tick_params(axis='y', which='both', color='white')

                # # Only show tick marks for octaves (pitch % 12 == 0)
                # for tick in self._ax.yaxis.get_major_ticks():
                #     if tick.get_loc() % 12 != 0:  # If not an octave
                #         tick.tick1line.set_visible(False)  # Hide left tick
                #         tick.tick2line.set_visible(False)  # Hide right tick

                # Where the VERTICAL axis is defined - Chromatic Keys
                chromatic_keys: list[str] = ["C", "", "D", "", "E", "F", "", "G", "", "A", "", "B"]
                
                y_labels = [
                    chromatic_keys[pitch % 12] + (str(pitch // 12 - 1) if pitch % 12 == 0 else "")
                    for pitch in range(min_pitch, max_pitch + 1)
                ]  # Bold Middle C
                self._ax.set_yticklabels(y_labels, fontsize=7, fontweight='bold')

                # # Adjust alignment and shift
                # for label in self._ax.get_yticklabels():
                #     label.set_horizontalalignment("right")  # right-align text
                #     label.set_x(-0.005)                     # shift a bit left (tweak as needed)

                self._ax.set_ylim(min_pitch - 0.5, max_pitch + 0.5)  # Ensure all notes fit

                # Shade and shorten black keys and enlarge B3 and C4 keys
                for pitch in range(min_pitch, max_pitch + 1):
                    if o.is_black_key(pitch):   # Make it less taller, 0.6 instead of 1.0
                        self._ax.axhspan(pitch - 0.3, pitch + 0.3, color='lightgray', alpha=0.5)

                staff_modes: dict[int, int] = {}
                staff_tonic_keys: dict[int, int] = {}
                staff_sharps_or_flats: dict[int, list[int]] = {}

                printed_channel_number: dict[int, bool] = {}
                last_mode_measure: int = -1         # Tracker
                last_tonic_key_measure: int = -1
                last_sharps_or_flats_measure: int = -1
                
                # Plot each single note
                for single_note in note_plotlist:
                    note_channel_0: int = single_note["channel"]
                    channel_color = Plot._channel_colors[note_channel_0]

                    if o.is_black_key(round(single_note["pitch"])):
                        bar_height: float = 0.25
                    else:
                        bar_height: float = 0.40
                    bar_hatch: str = ''
                    line_style: str = 'solid'
                    if isinstance(single_note["self"], oe.Polyphony):
                        line_style = 'dashed'
                    elif isinstance(single_note["self"], oe.Rhythm):
                        line_style = 'dotted'
                    edge_color: str = 'black'

                    color_alpha: float = round(0.3 + 0.7 * (single_note["velocity"] / 127) ** 2, 2)
                    if single_note["velocity"] > 127:
                        edge_color = 'red'
                        color_alpha = 1.0
                    elif single_note["velocity"] < 0:
                        edge_color = 'blue'
                        color_alpha = 1.0
                    
                    if single_note["masked"]:
                        color_alpha = 0.2

                    if not single_note["enabled"]:
                        edge_color = 'white'
                        color_alpha = 0.25

                    self._ax.barh(y=single_note["pitch"], width = float(single_note["position_off"] - single_note["position_on"]), left = float(single_note["position_on"]), 
                            height=bar_height, color=channel_color, hatch=bar_hatch, edgecolor=edge_color, linewidth=1.0, linestyle=line_style, alpha=color_alpha)

                    info: str = ""
                    if isinstance(single_note["self"], oe.Composed):
                        info += " " + single_note["self"].__class__.__name__
                    self._ax.text(float(single_note["position_on"]), single_note["pitch"] + 0.3, info, ha='left', va='bottom', fontsize=4,
                        color='black',  # Outline color
                        path_effects=[patheffects.withStroke(linewidth=1.0, foreground=channel_color)],
                        alpha=color_alpha)
                
                    if "middle_pitch" in single_note:
                        self._ax.hlines(y=single_note["middle_pitch"], xmin=float(single_note["position_on"]), xmax=float(single_note["position_off"]), 
                                        color='black', linewidth=0.5, alpha=color_alpha)

                    # note Measures to keep track of
                    note_measure: int = int(single_note["position_on"] // beats_per_measure)
                    flag_update_key_signature: bool = False

                    # Sets the Measure KeySignature if not yet set
                    if note_measure not in staff_modes: # Major, minor, Locrian, etc...

                        # Updates the last_mode_measure (Keeps track of the last measure staff data)
                        changed_last_mode_measure: int = last_mode_measure
                        while changed_last_mode_measure < note_measure and changed_last_mode_measure not in staff_modes:
                            changed_last_mode_measure += 1
                        if changed_last_mode_measure < note_measure:
                            last_mode_measure = changed_last_mode_measure
                    
                        mode_0: int = single_note["mode"]  # Mode here is the same as Major, minor, Locrian, etc...
                        if last_mode_measure < 0 or staff_modes[last_mode_measure] != mode_0:
                            staff_modes[note_measure] = mode_0  # It's the Note KeySignature that is Plotted
                            scale_mode: int = mode_0 % 9 + 1
                            mode_marker: str = og.Scale._names[scale_mode][0]
                            base_pitch: int = max_pitch - 12
                            self._ax.text(float(note_measure * beats_per_measure) + 0.05, base_pitch + 12, mode_marker, ha='left', va='center', fontsize=6, color='black')
                            flag_update_key_signature = True
                            last_mode_measure = note_measure
                    else:
                        last_mode_measure = note_measure

                    if note_measure not in staff_tonic_keys:    # The T marking the Tonic
                        
                        # Updates the last_tonic_key_measure
                        changed_last_tonic_key_measure: int = last_tonic_key_measure
                        while changed_last_tonic_key_measure < note_measure and changed_last_tonic_key_measure not in staff_tonic_keys:
                            changed_last_tonic_key_measure += 1
                        if changed_last_tonic_key_measure < note_measure:
                            last_tonic_key_measure = changed_last_tonic_key_measure
                    
                        tonic_key: int = single_note["tonic_key"]
                        if last_tonic_key_measure < 0 or staff_tonic_keys[last_tonic_key_measure] != tonic_key:
                            staff_tonic_keys[note_measure] = tonic_key
                            base_pitch: int = max_pitch - 12
                            self._ax.text(float(note_measure * beats_per_measure) + 0.05, base_pitch + tonic_key, 'T', ha='left', va='center', fontsize=5, color='black')
                            flag_update_key_signature = True
                            last_tonic_key_measure = note_measure
                    else:
                        last_tonic_key_measure = note_measure

                    if note_measure not in staff_sharps_or_flats: # Concerning the KeySignature, sharps, > 0 or flats, < 0, from -7 to +7
                        if flag_update_key_signature:
                            diatonic_mode_0: int = staff_modes[last_mode_measure]
                            diatonic_scale: list[int] = og.Scale.get_diatonic_scale(diatonic_mode_0 + 1)
                            tonic_key: int = staff_tonic_keys[last_tonic_key_measure]
                            scale_accidentals: list[int] = og.Scale.sharps_or_flats_picker(tonic_key, diatonic_scale)
                            if last_sharps_or_flats_measure < 0 or staff_sharps_or_flats[last_sharps_or_flats_measure] != scale_accidentals:
                                staff_sharps_or_flats[note_measure] = scale_accidentals
                                
                                for accidental_key, accidental in enumerate(scale_accidentals):
                                    chromatic_pitch: int = base_pitch
                                    if accidental > 0:
                                        accidental_key += 1
                                        chromatic_pitch += accidental_key % 12
                                        self._ax.text(float(note_measure * beats_per_measure) - 0.05, chromatic_pitch, '♯', ha='right', va='center', fontsize=10, fontweight='bold', color='black')
                                    elif accidental < 0:
                                        accidental_key -= 1
                                        chromatic_pitch += accidental_key % 12
                                        self._ax.text(float(note_measure * beats_per_measure) - 0.05, chromatic_pitch, '♭', ha='right', va='center', fontsize=10, fontweight='bold', color='black')

                                last_sharps_or_flats_measure = note_measure
                    else:
                        last_sharps_or_flats_measure = note_measure


                    # Where the bar accidentals are plotted individually for each Note on the left side of them
                    if single_note["accidentals"]:
                        symbol: str = ''
                        if single_note["accidentals"] > 0: # Sharped
                            symbol = '♯' * single_note["accidentals"]
                        else:                       # Flattened
                            symbol = '♭' * (single_note["accidentals"] * -1)
                        y_pos: int = single_note["pitch"]
                        x_pos = float(single_note["position_on"]) - 0.15
                        self._ax.text(x_pos, y_pos, symbol, ha='center', va='center', fontsize=8, fontweight='bold',
                            color='black',  # Outline color
                            path_effects=[patheffects.withStroke(linewidth=1.4, foreground=channel_color)],
                            alpha=color_alpha)

                    if note_channel_0 not in printed_channel_number:
                        y_pos: int = single_note["pitch"] + 0.2
                        x_pos = (float(single_note["position_on"]) + float(single_note["position_off"])) / 2
                        self._ax.text(x_pos, y_pos, note_channel_0 + 1, ha='center', va='bottom', fontsize=8,
                            color='black',  # Outline color
                            path_effects=[patheffects.withStroke(linewidth=1.0, foreground=channel_color)],
                            alpha=color_alpha)
                        printed_channel_number[note_channel_0] = True
                      
            # Plot each single rest
            for single_rest in rest_plotlist:
                # Available hatch patterns: '/', '\\', '|', '-', '+', 'x', 'o', 'O', '.', '*'
                color_alpha: float = 1.0
                if single_rest["masked"]:
                    color_alpha = 0.2
                self._ax.barh(y = 59.5, width = float(single_rest["position_off"] - single_rest["position_on"]), left = float(single_rest["position_on"]),
                    height=0.40, color='none', hatch='', edgecolor='black', linewidth=1.0, linestyle='solid', alpha = color_alpha)

                        
        # Plot Triggers
        elif trigger_plotlist or rest_plotlist:

            self._ax.set_ylabel("Samples")
            drum_kit_len: int = 0
            drum_kit_operand = og.DrumKit()
            if trigger_plotlist and trigger_plotlist[0]["owner_clip"]:
                drum_kit_operand << trigger_plotlist[0]["owner_clip"]._drum_kit
            drum_kit_len: int = drum_kit_operand.len()
            drum_kit: dict[str, int] = drum_kit_operand % dict()

            # Set Sample names ticks with Rest in the bottom
            self._ax.set_yticks(range(max(17, drum_kit_len + 1)))  # Needs to accommodate all labels, so, it's 17
            self._ax.tick_params(axis='y', which='both', length=0)

            y_labels = ['Rest']
            if trigger_plotlist:
                y_labels += [
                        key for key in drum_kit.keys()
                    ]
            if len(y_labels) < 17:
                y_labels.extend(
                    sample_i for sample_i in range(len(y_labels), 17)
                )
            self._ax.set_yticklabels(y_labels, fontsize=7, fontweight='bold')
            self._ax.set_ylim(0 - 0.5, max(16, drum_kit_len) + 0.5)  # Ensure all channels fit

            # Where the corner Coordinates are defined
            self._ax.format_coord = lambda x, y: (
                f"Time = {int(x / composition_tempo * 60 // 60)}'"
                f"{int(x / composition_tempo * 60 % 60)}''"
                f"{int(x / composition_tempo * 60_000 % 1000)}ms, "
                f"Measure = {int(x / beats_per_measure)}, "
                f"Beat = {int(x % beats_per_measure)}, "
                f"Step = {int(x / beats_per_measure * steps_per_measure % steps_per_measure)}, "
                f"Sample = {y_labels[round(y)]}"
            )

            # Shade Odd Samples (1 based) VERTICAL AXIS
            for single_trigger in range(max(16, drum_kit_len)):
                if single_trigger % 2 == 1:
                    self._ax.axhspan(single_trigger - 0.5, single_trigger + 0.5, color='lightgray', alpha=0.5)

            # Updates X-Axis data
            last_position = max(trigger["position_off"] for trigger in trigger_plotlist + rest_plotlist)
            last_position_measures = last_position / beats_per_measure
            last_position_measure = int(last_position_measures) # Trims extra length
            if last_position_measure != last_position_measures: # Includes the trimmed length
                last_position_measure += 1  # Adds only if the end doesn't coincide

            printed_channel_number: dict[int, bool] = {}

            # Plot triggers
            for single_trigger in trigger_plotlist:
                trigger_channel_0: int = single_trigger["channel"]
                channel_color = Plot._channel_colors[trigger_channel_0]

                bar_hatch: str = ''
                line_style: str = 'solid'
                edge_color: str = 'black'

                color_alpha: float = round(0.3 + 0.7 * (single_trigger["velocity"] / 127) ** 2, 2)

                if single_trigger["velocity"] > 127:
                    edge_color = 'red'
                    color_alpha = 1.0
                elif single_trigger["velocity"] < 0:
                    edge_color = 'blue'
                    color_alpha = 1.0

                if single_trigger["masked"]:
                    color_alpha = 0.2

                if not single_trigger["enabled"]:
                    edge_color = 'white'
                    color_alpha = 0.25
                    
                self._ax.barh(y = single_trigger["sample_id"], width = float(single_trigger["position_off"] - single_trigger["position_on"]), left = float(single_trigger["position_on"]), 
                        height=0.3, color=channel_color, hatch=bar_hatch, edgecolor=edge_color, linewidth=1.0, linestyle=line_style, alpha=color_alpha)

                info: str = ""
                if isinstance(single_trigger["self"], oe.Composed):
                    info += " " + single_trigger["self"].__class__.__name__
                self._ax.text(float(single_trigger["position_on"]), single_trigger["sample_id"] + 0.3, info, ha='left', va='bottom', fontsize=4,
                    color='black',  # Outline color
                    path_effects=[patheffects.withStroke(linewidth=1.0, foreground=channel_color)],
                    alpha=color_alpha)

                if trigger_channel_0 not in printed_channel_number:
                    y_pos: int = single_trigger["sample_id"] + 0.2
                    x_pos = (float(single_trigger["position_on"]) + float(single_trigger["position_off"])) / 2
                    self._ax.text(x_pos, y_pos, trigger_channel_0 + 1, ha='center', va='bottom', fontsize=8,
                        color='black',  # Outline color
                        path_effects=[patheffects.withStroke(linewidth=1.0, foreground=channel_color)],
                        alpha=color_alpha)
                    printed_channel_number[trigger_channel_0] = True
                      
            # Plot rests
            for single_rest in rest_plotlist:
                # Available hatch patterns: '/', '\\', '|', '-', '+', 'x', 'o', 'O', '.', '*'
                color_alpha: float = 1.0
                if single_rest["masked"]:
                    color_alpha = 0.2
                self._ax.barh(y = 0.0, width = float(single_rest["position_off"] - single_rest["position_on"]), left = float(single_rest["position_on"]),
                    height=0.30, color='none', hatch='', edgecolor='black', linewidth=1.0, linestyle='solid', alpha = color_alpha)

                                 
        # Plot Automations
        elif automation_plotlist:

            self._ax.set_ylabel("Automation Values (MSB)")
            # Where the corner Coordinates are defined
            self._ax.format_coord = lambda x, y: (
                f"Position = {round(x, 2)}beats ({int(x / composition_tempo * 60 // 60)}'"
                f"{int(x / composition_tempo * 60 % 60)}''"
                f"{int(x / composition_tempo * 60_000 % 1000)}ms), "
                f"Measure = {int(x / beats_per_measure)}, "
                f"Beat = {int(x % beats_per_measure)}, "
                f"Step = {int(x / beats_per_measure * steps_per_measure % steps_per_measure)}, "
                f"Value = {int(y + 0.5)}"
            )

            automation_plotlist: list[dict] = [
                    element_dict["automation"] for element_dict in plotlist
                    if "automation" in element_dict and isinstance(element_dict["automation"]["self"], oe.Automatable)
                ]

            if automation_plotlist:

                # Updates X-Axis data
                last_position = max(automation["position"] for automation in automation_plotlist)
                last_position_measures = last_position / beats_per_measure
                last_position_measure = int(last_position_measures)
                if last_position_measure != last_position_measures:
                    last_position_measure += 1

                # Axis limits
                self._ax.set_ylim(-1, 128)
                # Ticks
                self._ax.set_yticks(range(0, 129, 8))

                # Dashed horizontal lines at multiples of 16 (except 64)
                for i in range(0, 129, 16):
                    if i != 64:
                        self._ax.axhline(y=i, color='gray', linestyle='--', linewidth=1)
                # Dashed line at y = 127
                self._ax.axhline(y=127, color='gray', linestyle='--', linewidth=1)
                # Solid line at y = 64
                self._ax.axhline(y=64, color='gray', linestyle='-', linewidth=1.5)

                automation_channel_groups: list[tuple[int, int]] = []
                for single_automation in automation_plotlist:
                    channel_group = (
                        single_automation["channel"],
                        single_automation["group_id"]
                    )
                    if channel_group not in automation_channel_groups:
                        automation_channel_groups.append(channel_group)

                # Plot automations
                for channel_group in automation_channel_groups:
                    channel_color = Plot._channel_colors[channel_group[0]]
                    channel_group_plotlist = [
                        channel_automation for channel_automation in automation_plotlist
                        if channel_automation["channel"] == channel_group[0]
                        and channel_automation["group_id"] == channel_group[1]
                    ]

                    if channel_group_plotlist:

                        # Plot the stepped line connecting all points
                        x: list[float]  = [float(a["position"]) for a in channel_group_plotlist]
                        y: list[int]    = [a["value"] for a in channel_group_plotlist]

                        automation_last_dot: dict = channel_group_plotlist[-1]
                        automation_operand = automation_last_dot["self"]

                        # Stepped line connecting the points
                        self._ax.plot(x, y, linestyle='-', drawstyle='steps-post', color=channel_color, linewidth=0.5)
                        
                        if automation_last_dot["masked"]:
                            color_alpha = 0.2
                        else:
                            color_alpha = 1.0

                        edge_color: str = 'black'
                        if not automation_last_dot["enabled"]:
                            edge_color = 'white'
                            color_alpha = 0.25
                        
                        # Actual data points
                        marker: str = 'o'
                        info: str = str(channel_group[0] + 1)
                        match automation_operand:
                            case oe.ControlChange():
                                info += f".{automation_operand._number}"
                            case oe.Aftertouch():
                                marker = 'v'
                                info += f".A"
                            case _: # PitchBend
                                marker = 'P'
                                info += f".P"

                        self._ax.plot(x, y, marker=marker, linestyle='None', color=channel_color,
                                    markeredgecolor=edge_color, markeredgewidth=1, markersize=6, alpha = color_alpha)

                        # Add the tailed line up to the end of the chart
                        x = [
                            float(channel_group_plotlist[-1]["position"]),
                            float(last_position_measure * beats_per_measure)
                        ]
                        y = [
                            channel_group_plotlist[-1]["value"],
                            channel_group_plotlist[-1]["value"]
                        ]

                        # Stepped line connecting the points
                        self._ax.plot(x, y, linestyle='-', drawstyle='steps-post', color=channel_color, linewidth=0.5)
                        # Actual data points
                        self._ax.plot(x, y, marker='None', linestyle='None', color=channel_color, markersize=6)

                        y_pos: int = automation_last_dot["value"] + 2
                        x_pos = automation_last_dot["position"]
                        self._ax.text(x_pos, y_pos, info, ha='center', va='bottom', fontsize=8,
                            color='black',  # Outline color
                            path_effects=[patheffects.withStroke(linewidth=1.0, foreground=channel_color)],
                            alpha=color_alpha)

        else:  # Empty watermark

            self._ax.set_yticklabels([])

            # Updates X-Axis data
            last_position_measures = 4

            # Add watermark text in the center of the plot
            self._ax.text(0.5, 0.5, 'EMPTY', 
                        transform=self._ax.transAxes,
                        fontsize=20,
                        color='gray',
                        alpha=0.5,
                        ha='center',
                        va='center',
                        fontweight='bold',
                        fontstyle='italic')
            
            # Optional: Add a subtle rectangle watermark
            self._ax.axhspan(-0.5, 16.5, color='lightgray', alpha=0.1)
                         

        # Draw vertical grid lines based on beats and measures
        one_extra_subdivision: float = quantization_beats
        four_measures_multiple: int = max(4, (last_position_measure - 1) // 4 * 4 + 4)
        step_positions = np.arange(0.0, float(four_measures_multiple * beats_per_measure + one_extra_subdivision), float(quantization_beats))
        beat_positions = np.arange(0.0, float(four_measures_multiple * beats_per_measure + one_extra_subdivision), 1)
        measure_positions = np.arange(0.0, float(four_measures_multiple * beats_per_measure + one_extra_subdivision), float(beats_per_measure))
    
        for measure_pos in measure_positions:
            self._ax.axvline(measure_pos, color='black', linestyle='-', alpha=1.0, linewidth=0.7)   # Measure lines
        for beat_pos in beat_positions:
            self._ax.axvline(beat_pos, color='gray', linestyle='-', alpha=0.5, linewidth=0.5)       # Beat lines
        for grid_pos in step_positions:
            self._ax.axvline(grid_pos, color='gray', linestyle='dotted', alpha=0.25, linewidth=0.5) # Step subdivisions

        # Set x-axis labels in 'Measure.Beat' format
        measure_labels = [
            f"{int(pos // float(beats_per_measure))}" for pos in measure_positions
        ]
        
        self._ax.set_xlabel(
            f"Measures played at {round(composition_tempo, 1)} bpm for "
            f"{int(length_beats / composition_tempo * 60 // 60)}'"
            f"{int(length_beats / composition_tempo * 60 % 60)}''"
            f"{int(length_beats / composition_tempo * 60_000 % 1000)}ms "
            f"with a Length of {length_beats} Beats "
            f"a Time Signature of {time_signature._top}/{time_signature._bottom} "
            f"and a Quantization of {quantization_beats} Beat"
        )

        self._ax.set_xticks(measure_positions)  # Only show measure & beat labels
        if four_measures_multiple > 100:
            self._ax.set_xticklabels(measure_labels, fontsize=6, rotation=45)
        else:
            self._ax.set_xticklabels(measure_labels, rotation=0)
        self._fig.canvas.draw_idle()

        return None


    def _run_play(self, even = None, loops: int = 1) -> Self:
        import threading
        iteration_self: oc.Composition = self._compositions[self._iteration_index]
        threading.Thread(target=Play.play, args=(iteration_self, loops)).start()
        return self


    def _run_rec(self, even = None, loops: int = 1) -> Self:
        import threading
        iteration_self: oc.Composition = self._compositions[self._iteration_index]
        threading.Thread(target=Rec.play, args=(iteration_self, loops)).start()
        return self


    def _run_composition(self, even = None, loops: int = 1) -> Self:
        import threading
        if isinstance(self.composition, oc.Composition):
            iteration_self: oc.Composition = self._compositions[self._iteration_index]
            iteration_composition: oc.Composition = self.composition + iteration_self
            threading.Thread(target=Play.play, args=(iteration_composition, loops)).start()
        return self


    def _plot_filename(self, composition: 'oc.Composition') -> str:
        # Process title separately (replace whitespace with underscores)
        processed_title = str(self.title).replace(" ", "_").replace("\t", "_").replace("\n", "_").replace("__", "_")
        composition_designations: list[str] = [
            processed_title,
            type(composition).__name__,
            f"{self._iteration_index}",
            f"{len(self._compositions) - 1}",
            o.checksum_to_string(composition.checksum())
        ]
        # 1. Filter empty strings and convert all parts to lowercase
        filtered_strings = [
            designation.strip().lower() 
            for designation in composition_designations 
            if designation
        ]
        # 2. Join with single underscore (no leading/trailing/double underscores)
        return "_".join(filtered_strings)


    def _run_save(self, even = None) -> Self:
        composition = self._compositions[self._iteration_index]
        file_name: str = self._plot_filename(composition) + "_save.json"
        composition >> Save(file_name)
        return self


    def _run_export(self, even = None) -> Self:
        composition = self._compositions[self._iteration_index]
        file_name: str = self._plot_filename(composition) + "_export.json"
        composition >> Export(file_name)
        return self


    def _run_render(self, even = None) -> Self:
        composition = self._compositions[self._iteration_index]
        file_name: str = self._plot_filename(composition) + "_render.mid"
        composition >> Render(file_name)
        return self


    @staticmethod
    def _disable_button(button: Button) -> Button:
        # Set disabled style
        button.label.set_color('lightgray')         # Light text
        button.ax.set_facecolor('none')             # No fill color
        button.hovercolor = 'none'
        for spine in button.ax.spines.values():
            spine.set_color('lightgray')
        return button


    @staticmethod
    def _enable_button(button: Button) -> Button:
        # Set enabled style
        button.ax.set_facecolor('white')
        button.hovercolor = 'gray'
        button.label.set_color('black')
        for spine in button.ax.spines.values():
            spine.set_color('black')
        return button


    def _on_move(self, event: MouseEvent) -> Self:
        if event.inaxes == self._ax:
            print(f"x = {event.xdata}, y = {event.ydata}")
        return self


    def _on_key(self, event: MouseEvent) -> Self:
        match event.key:
            case 'ctrl+p' | 'ctrl+enter':
                self._run_play(event, 4)
            case 'p' | 'enter':
                self._run_play(event)
            case 'o':
                self._run_rec(event)
            case 'ctrl+c' | 'ctrl+space' | 'ctrl+ ':
                self._run_composition(event, 4)
            case 'c' | ' ':
                self._run_composition(event)
            case 'S':
                self._run_save(event)
            case 'E':
                self._run_export(event)
            case 'R':
                self._run_render(event)
            case 'n':
                self._run_new(event)
            case ',':
                self._run_previous(event)
            case '.':
                self._run_next(event)
            case 'm':
                self._run_first(event)
            case '/' | "-" | ";":
                self._run_last(event)
            case 'escape':
                self._run_close(event)
        return self


    def _onclick(self, event: MouseEvent) -> Self:
        import threading
        if event.button == 3 and event.xdata is not None and event.ydata is not None:   # 1=left, 2=middle, 3=right
            composition = self._compositions[self._iteration_index]
            at_position_elements: list[oe.Element] = composition.at_position_elements(ra.Position(ra.Beats(event.xdata)))
            at_position_audible: list[oe.Note | oe.Trigger] = [
                single_audible.copy() for single_audible in at_position_elements
                if isinstance(single_audible, (oe.Note, oe.Trigger))
            ]
            if at_position_audible:
                if isinstance(at_position_audible[0], oe.Note):
                    # Sort by Pitch instead
                    at_position_audible.sort(key=lambda note:note.get_absolute_pitch())
                    minimum_position: Fraction = None
                    plotting_pitch: int = int(event.ydata + 0.5)
                    for single_note in at_position_audible:
                        if minimum_position is None:
                            minimum_position = single_note._position_beats
                            root_pitch: int = single_note._pitch.get_absolute_pitch()
                            single_note._pitch.set_absolute_pitch(plotting_pitch)
                            plotting_pitch -= root_pitch
                        else:
                            if single_note._position_beats < minimum_position:
                                minimum_position = single_note._position_beats
                            single_note._pitch += ou.Semitone(plotting_pitch)
                    for single_note in at_position_audible:
                        single_note._position_beats -= minimum_position
                elif self.by_channel:
                    if 0 <= round(event.ydata - 1) < 16:
                        # Sort by Position in reverse instead
                        at_position_audible.sort(key=lambda audible:audible._position_beats * -1)
                        at_position_audible = [ at_position_audible[0] ]    # Just a single note is played
                        at_position_audible[0]._channel_0 = round(event.ydata - 1)
                        at_position_audible[0]._position_beats = Fraction(0)
                    else:
                        return self
                else:
                    # Sort by Pitch instead
                    plotting_sample_id: int = round(event.ydata)
                    matching_trigger: oe.Trigger = [
                        single_trigger for single_trigger in at_position_audible
                        if single_trigger.get_sample_id() == plotting_sample_id
                    ]
                    if matching_trigger:
                        matching_trigger[0]._position_beats = Fraction(0)
                        at_position_audible = matching_trigger
                    else:
                        at_position_audible.sort(key=lambda trigger:trigger.get_sample_id())
                        minimum_position: Fraction = None
                        for single_trigger in at_position_audible:
                            if minimum_position is None:
                                minimum_position = single_trigger._position_beats
                            elif single_trigger._position_beats < minimum_position:
                                minimum_position = single_trigger._position_beats
                        for single_trigger in at_position_audible:
                            single_trigger._position_beats -= minimum_position
                    
                threading.Thread(target=Play.play, args=(
                    oc.Clip( od.Pipe(at_position_audible) ),
                    1, False, False, False, 500, False
                )).start()
        return self


    def _start_plot(self, composition: 'oc.Composition') -> Self:
        # First composition and its plotting (i = 0) it's always the self copy
        self._compositions      = [ composition ]
        self._plot_lists        = [ composition.getPlotlist() ]
        self._plot_checksums    = [ o.checksum_to_string(composition.checksum()) ]
        if not isinstance(self.title, str):
            self.title = composition._name
        return self


    def plot_composition(self, composition: 'oc.Composition') -> Self:
        """
        Plots the `Note`s in a `Composition`, if it has no Notes it plots the existing `Automation` instead.

        Args:
            composition (Composition): A composition to be played together with the plotted one.

        Returns:
            Composition: Returns the presently plotted composition.
        """
        self._start_plot(composition)

        if self.transformation is not None:
            self.transformation.reset() # No surprises

        # Enable interactive mode (doesn't block the execution)
        plt.ion()

        # Where the window title is set too
        self._fig, self._ax = plt.subplots(num=self.title, figsize=(12, 6))
        self._add_events()

        # Plot the Composition
        self._plot_elements()

        # Where the padding is set
        plt.tight_layout()

        plt.subplots_adjust(right=0.975)  # 2.5% right padding
        # Avoids too thick hatch lines
        plt.rcParams['hatch.linewidth'] = 3.00  # Where the HATCH thickness is set

        self._add_buttons()

        plt.show(block=self.block)

        return composition


    def _add_events(self):
        # Replace handler
        try:
            # self._fig.canvas.mpl_disconnect(self._fig.canvas.manager.key_press_handler_id)
            # mpl.rcParams['keymap.back'].remove('left')
            # mpl.rcParams['keymap.forward'].remove('right')

            # Get the current keymap
            current_keymap: list = plt.rcParams['keymap.all_axes']
            # Remove the 'p' key binding
            current_keymap.remove('p')
            current_keymap.remove('s')
            # Update the rcParams
            plt.rcParams['keymap.all_axes'] = current_keymap
        except Exception as e:
            pass    # No need to print anything
            # print(f"Unable to disable default keys!")

        self._fig.canvas.mpl_connect('key_press_event', lambda event: self._on_key(event))
        self._fig.canvas.mpl_connect('button_press_event', lambda event: self._onclick(event))
        self._fig.canvas.mpl_connect('close_event', self._run_close)


    def _add_buttons(self):
        # Buttons are vertically spaced by 0.060

        # Play Button Widget
        y_position: float = 0.888
        ax_button = plt.axes([0.979, y_position, 0.015, 0.05])
        self._play_button = Button(ax_button, 'p', color='white', hovercolor='grey')
        self._play_button.on_clicked(self._run_play)

        # Rec Button Widget
        y_position -= 0.060
        ax_button = plt.axes([0.979, y_position, 0.015, 0.05])
        self._rec_button = Button(ax_button, 'o', color='white', hovercolor='grey')
        self._rec_button.on_clicked(self._run_rec)

        # Composition Button Widget
        y_position -= 0.060
        ax_button = plt.axes([0.979, y_position, 0.015, 0.05])
        self._composition_button = Button(ax_button, 'c', color='white', hovercolor='grey')
        self._composition_button.on_clicked(self._run_composition)

        # Previous Button Widget
        y_position -= 0.060
        ax_button = plt.axes([0.979, y_position, 0.015, 0.05])
        self._previous_button = Button(ax_button, '<', color='white', hovercolor='grey')
        self._previous_button.on_clicked(self._run_previous)

        # Next Button Widget
        y_position -= 0.060
        ax_button = plt.axes([0.979, y_position, 0.015, 0.05])
        self._next_button = Button(ax_button, '>', color='white', hovercolor='grey')
        self._next_button.on_clicked(self._run_next)

        # New Button Widget
        y_position -= 0.060
        ax_button = plt.axes([0.979, y_position, 0.015, 0.05])
        self._new_button = Button(ax_button, 'n', color='white', hovercolor='grey')
        self._new_button.on_clicked(self._run_new)

        # Save Button Widget
        y_position -= 0.060 * 3
        ax_button = plt.axes([0.979, y_position, 0.015, 0.05])
        self._save_button = Button(ax_button, 'S', color='white', hovercolor='grey')
        self._save_button.on_clicked(self._run_save)

        # Execution Button Widget
        y_position -= 0.060
        ax_button = plt.axes([0.979, y_position, 0.015, 0.05])
        self._export_button = Button(ax_button, 'E', color='white', hovercolor='grey')
        self._export_button.on_clicked(self._run_export)

        # Render Button Widget
        y_position -= 0.060
        ax_button = plt.axes([0.979, y_position, 0.015, 0.05])
        self._render_button = Button(ax_button, 'R', color='white', hovercolor='grey')
        self._render_button.on_clicked(self._run_render)

        if not isinstance(self.composition, oc.Composition):
            # Composition Button Widget
            self._disable_button(self._composition_button)

        # Previous Button Widget
        if self._iteration_index == 0:
            self._disable_button(self._previous_button)
        # Next Button Widget
        self._disable_button(self._next_button)

        if not isinstance(self.transformation, tr.Transformation):
            self._disable_button(self._new_button)


    def _run_close(self, event=None) -> Self:
        plt.close(self._fig)
        return self


    def _run_first(self, even = None) -> Self:
        if self._iteration_index > 0:
            self._iteration_index = 0
            self._plot_elements()
            self._enable_button(self._next_button)
            if self._iteration_index == 0:
                self._disable_button(self._previous_button)
        return self


    def _run_previous(self, even = None) -> Self:
        if self._iteration_index > 0:
            self._iteration_index -= 1
            self._plot_elements()
            self._enable_button(self._next_button)
            if self._iteration_index == 0:
                self._disable_button(self._previous_button)
        return self


    def _run_next(self, even = None) -> Self:
        if self._iteration_index < len(self._plot_lists) - 1:
            self._iteration_index += 1
            self._plot_elements()
            self._enable_button(self._previous_button)
            if self._iteration_index == len(self._plot_lists) - 1:
                self._disable_button(self._next_button)
        return self


    def _run_last(self, even = None) -> Self:
        if self._iteration_index < len(self._plot_lists) - 1:
            self._iteration_index = len(self._plot_lists) - 1
            self._plot_elements()
            self._enable_button(self._previous_button)
            if self._iteration_index == len(self._plot_lists) - 1:
                self._disable_button(self._next_button)
        return self


    def _run_new(self, even = None) -> Self:
        # Guarantees it's a transformation and the list items are of `Clip` type
        if isinstance(self.transformation, tr.Transformation) and isinstance(self._compositions[0], oc.Clip):
            new_iteration = self.transformation.new_iteration(self._compositions)
            if isinstance(new_iteration, oc.Clip):
                self._iteration_index = len(self._compositions)
                new_iteration._plot_iteration = self._iteration_index
                plotlist: list[dict] = new_iteration.getPlotlist()
                new_checksum_str: str = o.checksum_to_string(new_iteration.checksum())
                self._compositions.append(new_iteration)
                self._plot_lists.append(plotlist)
                self._plot_checksums.append(new_checksum_str)
                self._plot_elements()
                self._enable_button(self._previous_button)
                self._disable_button(self._next_button)
        return self



class ArticulatedPlot(Plot):
    """Process -> Plot -> ArticulatedPlot.

    The controller is a callable that receives a `Clip` and eight integer
    parameters, and returns the transformed `Clip`.

    Args
    ----
    articulator : Callable : A function accepting a Clip and a list of 8
        integers, given by the controller as CC messages from 16 to 23.
    device (str) : Part of the device name that sends the CC messages.
    title (str) : A title to give to the chart in order to identify it.
    block (bool) : Suspends the program until the chart is closed.
    composition (Composition) : A composition to be played together with the plotted one.
    by_channel (bool) : Allows the visualization in a Drum Machine alike instead of by Pitch.
    """
    def __init__(
        self,
        articulator: Callable[['oc.Clip', list[int]], 'oc.Clip'] = None,
        device: str | None = None,
        title: str | None = None,
        block: bool = True,
        composition: Optional['oc.Composition'] = None,
        by_channel: bool = False
    ):
        super().__init__(None, title, block, composition, by_channel)
        self.articulator = articulator
        self.state: dict = {}

        self._controller = None
        if device is not None:
            self._controller = MidiController(device)

        self._controller_timer = None
        self._axes: list[int] = [0] * 8
        self._increments: list[int] = [0] * 8


    @property
    def axes(self) -> list[int]:
        return self._axes.copy()


    @property
    def increments(self) -> list[int]:
        return self._increments.copy()

    
    @property
    def original(self) -> 'oc.Clip':
        return self._compositions[0].copy()

    
    @property
    def current(self) -> 'oc.Clip':
        return self._compositions[1].copy()


    def _get_chart_title(self, checksum_str: str, beats_per_measure: Fraction) -> str:
        """Build the chart title for the current composition."""

        chart_title = super()._get_chart_title(checksum_str, beats_per_measure)
        if self._iteration_index == 0:
            chart_title += f" - Articulator axes: [-, -, -, -, -, -, -, -]"
        else:
            chart_title += f" - Articulator axes: {self._axes}"

        return chart_title


    def _add_events(self):
        super()._add_events()
        # Replace handler
        try:
            # Disable Matplotlib's default quit shortcut
            plt.rcParams['keymap.quit'] = [
                key for key in plt.rcParams['keymap.quit']
                if key != 'q'
            ]
        except Exception as e:
            pass    # No need to print anything
            # print(f"Unable to disable default keys!")
        if self._controller is not None:
            self._controller_timer = self._fig.canvas.new_timer(interval=50)
            self._controller_timer.add_callback(self._update_controller_plot)
            self._controller_timer.start()


    def articulate(
        self,
        clip: 'oc.Clip',
        parameters: list[int]
    ) -> 'oc.Clip':
        """Generate a transformed Clip from the original Clip and CC values."""

        if self.articulator is None:
            return clip

        return self.articulator(clip, parameters)


    def _update_midi_controller_axes(self) -> Self:
        if self._controller is not None:
            self._controller.set_values(self._axes)
        return self


    def _increment_axis(self, axis: int) -> bool:
        axis_value: int = self._axes[axis]
        if axis_value < 127:
            self._increments = [0] * 8
            self._increments[axis] += 1
            self._axes[axis] += 1
            self._update_midi_controller_axes()._update_plot_list()._plot_elements()
            return True
        return False


    def _decrement_axis(self, axis: int) -> bool:
        axis_value: int = self._axes[axis]
        if axis_value > 0:
            self._increments = [0] * 8
            self._increments[axis] -= 1
            self._axes[axis] -= 1
            self._update_midi_controller_axes()._update_plot_list()._plot_elements()
            return True
        return False


    def _increment_axis_10(self, axis: int) -> bool:
        axis_value: int = self._axes[axis]
        if axis_value + 10 < 128:
            self._increments = [0] * 8
            self._increments[axis] += 10
            self._axes[axis] += 10
            self._update_midi_controller_axes()._update_plot_list()._plot_elements()
            return True
        return False


    def _decrement_axis_10(self, axis: int) -> bool:
        axis_value: int = self._axes[axis]
        if axis_value - 10 >= 0:
            self._increments = [0] * 8
            self._increments[axis] -= 10
            self._axes[axis] -= 10
            self._update_midi_controller_axes()._update_plot_list()._plot_elements()
            return True
        return False


    def _on_key(self, event: MouseEvent) -> Self:
        match event.key:

            case '1':
                self._increment_axis(0)
            case 'ctrl+1':
                self._increment_axis_10(0)
            case 'q':
                self._decrement_axis(0)
            case 'ctrl+q':
                self._decrement_axis_10(0)

            case '2':
                self._increment_axis(1)
            case 'ctrl+2':
                self._increment_axis_10(1)
            case 'w':
                self._decrement_axis(1)
            case 'ctrl+w':
                self._decrement_axis_10(1)
            
            case '3':
                self._increment_axis(2)
            case 'ctrl+3':
                self._increment_axis_10(2)
            case 'e':
                self._decrement_axis(2)
            case 'ctrl+e':
                self._decrement_axis_10(2)
            
            case '4':
                self._increment_axis(3)
            case 'ctrl+4':
                self._increment_axis_10(3)
            case 'r':
                self._decrement_axis(3)
            case 'ctrl+r':
                self._decrement_axis_10(3)
            
            case '5':
                self._increment_axis(4)
            case 'ctrl+5':
                self._increment_axis_10(4)
            case 't':
                self._decrement_axis(4)
            case 'ctrl+t':
                self._decrement_axis_10(4)
            
            case '6':
                self._increment_axis(5)
            case 'ctrl+6':
                self._increment_axis_10(5)
            case 'y':
                self._decrement_axis(5)
            case 'ctrl+y':
                self._decrement_axis_10(5)
            
            case '7':
                self._increment_axis(6)
            case 'ctrl+7':
                self._increment_axis_10(6)
            case 'u':
                self._decrement_axis(6)
            case 'ctrl+u':
                self._decrement_axis_10(6)
            
            case '8':
                self._increment_axis(7)
            case 'ctrl+8':
                self._increment_axis_10(7)
            case 'i':
                self._decrement_axis(7)
            case 'ctrl+i':
                self._decrement_axis_10(7)
            
            case _:
                super()._on_key(event)
        return self


    def _add_buttons(self):
        super()._add_buttons()
        self._enable_button(self._previous_button)


    def _start_plot(self, composition: 'oc.Composition') -> Self:

        super()._start_plot(composition)

        # Extend compositions list to len 2
        self._compositions.append(oc.Clip())
        self._plot_lists.append([])
        self._plot_checksums.append("0000")

        return self._update_plot_list()


    def _update_plot_list(self) -> Self:
        # Always generate from the original Clip, never from index 1.
        original: oc.Clip = self._compositions[0]
        generated: oc.Clip = self.articulate(original.copy(), self._axes.copy())

        if not isinstance(generated, oc.Clip):
            raise TypeError("The generator must return a Clip.")
        
        generated._plot_axes = self._axes.copy()

        # The generated Clip always occupies index 1.
        plotlist = generated.getPlotlist()
        checksum = o.checksum_to_string(generated.checksum())
        
        self._compositions[1] = generated
        self._plot_lists[1] = plotlist
        self._plot_checksums[1] = checksum

        self._iteration_index = 1

        return self


    def _update_controller_plot(self) -> bool:
        """Update the generated Clip when MIDI controller values change."""

        axes = self._controller.values()
        if axes == self._axes:
            return True

        for axis in range(8):
            self._increments[axis] = axes[axis] - self._axes[axis]
        self._axes = axes
        self._update_plot_list()._plot_elements()

        return True


    def _close_controller(self, event=None) -> None:
        """Stop controller polling and release the MIDI input."""

        if self._controller_timer is not None:
            self._controller_timer.stop()
            self._controller_timer = None

        if self._controller is not None:
            self._controller.close()


    def _run_close(self, event=None) -> Self:
        self._close_controller()
        plt.close(self._fig)
        return self



class Play(Process):
    """`Process -> Play`

    Plays an `Element` or a `Composition` straight on into the `JsonMidiPlayer` program.

    Args:
        loops (int): The amount of loops for the playing, the default is 1.
        verbose (bool): Defines the `verbose` mode of the playing.
        plot (bool): Plots a chart before playing it.
        block (bool): Blocks the Plot until is closed and then plays the plotted content.
    """
    def __init__(self, loops: int = 1, verbose: bool = False, plot: bool = False, block: bool = False,
                 talkie_delay_ms: int = 500, set_length: bool = True):
        super().__init__()
        self._rec_transport: bool = False
        self.loops = loops
        self.verbose = verbose
        self.plot = plot
        self.block = block
        self.talkie_delay_ms = talkie_delay_ms
        self.set_length = set_length
        

    def process(self, operand: o.T) -> o.T:
        import threading
        match operand:
            case oc.Composition():
                if operand._items:
                    composition_length: ra.Length = operand.playable_length()
                    composition_length_beats: Fraction = composition_length._rational   # Implicit rounding
                    clocking: dict[str, list] = og.settings.getPlaylistClocking(composition_length_beats)
                    talkie: dict[str, list] = og.settings.getPlaylistTalkie()
                    if not self.set_length:
                        clocking = og.settings.getPlaylistClocking()
                    playlist: list[dict] = operand.getPlaylist()  # Where the heavy lifting method is called
                    if self.plot and self.block:
                        # Start the function in a new process
                        process = threading.Thread(target=c.playJsonMidiPlay,
                                                   args=(clocking, talkie, playlist,
                                                         self.loops,
                                                         self._rec_transport,
                                                         og.settings._mtc_fps,
                                                         self.verbose,
                                                         self.talkie_delay_ms))
                        process.start()
                        operand >> Plot(self.block)
                    else:
                        if self.plot and not self.block:
                            operand >> Plot(self.block)
                        c.playJsonMidiPlay(clocking, playlist,
                                            self.loops,
                                            self._rec_transport,
                                            og.settings._mtc_fps,
                                            self.verbose,
                                            self.talkie_delay_ms)
                else:
                    print(f"Warning: Trying to play an **empty** list!")
            case oe.Element():
                clocking: dict[str, list] = og.settings.getPlaylistClocking()
                talkie: dict[str, list] = og.settings.getPlaylistTalkie()
                playlist: list[dict] = operand.getPlaylist()  # Where the heavy lifting method is called
                if self.plot and self.block:
                    # Start the function in a new process
                    process = threading.Thread(target=c.playJsonMidiPlay,
                                               args=(clocking, talkie, playlist,
                                                         self.loops,
                                                         self._rec_transport,
                                                         og.settings._mtc_fps,
                                                         self.verbose,
                                                         self.talkie_delay_ms))
                    process.start()
                    operand >> Plot(self.block)
                else:
                    if self.plot and not self.block:
                        operand >> Plot(self.block)
                    c.playJsonMidiPlay(clocking, playlist, talkie,
                                            self.loops,
                                            self._rec_transport,
                                            og.settings._mtc_fps,
                                            self.verbose,
                                            self.talkie_delay_ms)
            case od.Line():
                line_clip = oc.Clip(operand)
                self.__rrshift__(line_clip)
            case str():
                line = od.Line(operand)
                self.__rrshift__(line)
            case od.Import():
                if operand._data:
                    clocking: dict[str, list] = operand._data["clocking"]
                    playlist: list[dict] = operand._data["playlist"]
                    c.playJsonMidiPlay(clocking, playlist,
                                            self.loops,
                                            self._rec_transport,
                                            og.settings._mtc_fps,
                                            self.verbose,
                                            self.talkie_delay_ms)
        return operand

    
    @staticmethod
    def play(operand: o.T, *parameters) -> o.T:
        return Play(*parameters).__rrshift__(operand)



class Rec(Play):
    """`Process -> Play -> Rec`

    Sets the transport control in record mode while playing.

    Args:
        verbose (bool): Defines the `verbose` mode of the playing.
        plot (bool): Plots a chart before playing it.
        block (bool): Blocks the Plot until is closed and then plays the plotted content.
    """
    def __init__(self, loops: int = 1, verbose: bool = False, plot: bool = False, block: bool = False, talkie_delay_ms: int = 500):
        super().__init__(loops, verbose, plot, block, talkie_delay_ms)
        self._rec_transport = True  # Enables the transport control in Record mode


    @staticmethod
    def play(operand: o.T, *parameters) -> o.T:
        return Rec(*parameters).__rrshift__(operand)

        

class Print(Process):
    """`Process -> Print`

    Prints the Operand's parameters in a JSON alike layout if it's an `Operand` being given,
    otherwise prints directly like the common `print` function.

    Args:
        formatted (bool): If False prints the `Operand` content in a single line.
    """
    def __init__(self, serialization: bool = False):
        super().__init__()
        self.serialization = serialization

    def process(self, operand: o.T) -> o.T:
        import json
        match operand:
            case oc.Container():
                self.process(operand._items)
            case o.Operand():
                if self.serialization:
                    serialized_json_str = json.dumps(operand.getSerialization())
                    json_object = json.loads(serialized_json_str)
                    json_formatted_str = json.dumps(json_object, indent=4)
                    print(json_formatted_str)
                else:
                    print(operand % str())
            case list():
                print_list = list()
                for value in operand:
                    match value:
                        case o.Operand():
                            print_list.append(value % str())
                        case _:
                            print_list.append(value)
                print(print_list)
            case _:
                print(operand)
        return operand



class Read(Process):
    """`Process -> Read`

    Reads the keyboard input. Press and release SHIFT for each Element. Press ENTER to stop.

    Args:
        None
    """
    def process(self, operand: o.T) -> o.T:
        if isinstance(operand, (oe.Element, ou.Tempo)):
            return operand.read()
        else:
            print(f"Warning: Operand is NOT an `Element` or a `Tempo`!")
        return super().__rrshift__(operand)



from threading import Lock, Event

try:
    import rtmidi
except ImportError:
    print(f"{RED}Error: The 'python-rtmidi' library is not installed.{RESET}")
    print("Please install it by running 'python -m pip install python-rtmidi'.")


class MidiController:

    CONTROLLERS = range(16, 24)

    def __init__(self, device_name: str):
        self._midi_in = None
        self._lock = Lock()
        self._values = [0] * len(self.CONTROLLERS)
        self._error = None
        self._port_name = None
        self._key_pressed = Event()
        self._key_number = None

        device_name = device_name.strip()

        if not device_name:
            self._error = "A MIDI device name must be provided."
            return

        if rtmidi is None:
            self._error = "python-rtmidi is not installed."
            return

        midi_in = None
        port_open = False
        callback_set = False

        try:
            midi_in = rtmidi.MidiIn()
            ports = midi_in.get_ports()

            matches = [
                (index, name)
                for index, name in enumerate(ports)
                if device_name.casefold() in name.casefold()
            ]

            if not matches:
                self._error = (
                    f"No MIDI input port matches '{device_name}'."
                )
                return

            if len(matches) > 1:
                names = ", ".join(name for _, name in matches)
                self._error = (
                    f"Ambiguous MIDI port '{device_name}': {names}"
                )
                return

            index, self._port_name = matches[0]

            midi_in.open_port(index)
            port_open = True

            midi_in.set_callback(self._receive)
            callback_set = True

            self._midi_in = midi_in

        except Exception as error:
            self._error = str(error)

            if midi_in is not None:
                if callback_set:
                    try:
                        midi_in.cancel_callback()
                    except Exception:
                        pass

                if port_open:
                    try:
                        midi_in.close_port()
                    except Exception:
                        pass


    @property
    def available(self) -> bool:
        return self._midi_in is not None


    @property
    def error(self) -> str | None:
        return self._error


    @property
    def port_name(self) -> str | None:
        return self._port_name

    
    def close(self) -> None:
        """Close the MIDI input port and release its resources."""

        midi_in = self._midi_in
        self._midi_in = None

        if midi_in is not None:
            try:
                midi_in.cancel_callback()
            finally:
                midi_in.close_port()


    def _receive(self, event, data=None):
        message, _ = event

        if len(message) < 3:
            return

        status, number, value = message[:3]
        message_type = status & 0xF0

        if message_type == 0xB0:  # Control Change
            if number in self.CONTROLLERS:
                index = number - self.CONTROLLERS.start
                with self._lock:
                    self._values[index] = value

        elif message_type == 0x90 and value > 0:  # Note On
            with self._lock:
                self._key_number = number
                self._key_pressed.set()


    def value(self, index: int) -> int:
        """Return the current value of a axis."""
        with self._lock:
            return self._values[index]


    def values(self) -> list[int]:
        """Return a copy of the current axes values."""
        with self._lock:
            return self._values.copy()


    def set_value(self, index: int, value: int) -> None:
        """Set a axis value within the MIDI range 0–127."""
        if not 0 <= index < len(self._values):
            raise IndexError(f"Invalid axis index: {index}")

        if not 0 <= value <= 127:
            raise ValueError("axis value must be between 0 and 127.")

        with self._lock:
            self._values[index] = value


    def set_values(self, values: list[int]) -> None:
        """Sets the current axes values."""
        with self._lock:
            self._values = values.copy()


    def key_pressed(self) -> bool:
        """Read and consume the MIDI key latch."""
        if self._key_pressed.is_set():
            self._key_pressed.clear()
            return True
        return False


    def key_number(self) -> int | None:
        """Return the most recently pressed MIDI note."""
        with self._lock:
            return self._key_number


    @staticmethod
    def inputs() -> list[str]:
        """Return the names of all available MIDI input ports."""

        if rtmidi is None:
            return []

        midi_in = None

        try:
            midi_in = rtmidi.MidiIn()
            return midi_in.get_ports()

        except Exception:
            return []

        finally:
            if midi_in is not None:
                midi_in.close_port()


    def read_key(self) -> int | None:
        """Return and consume the most recently pressed MIDI note."""
        with self._lock:
            if not self._key_pressed.is_set():
                return None

            self._key_pressed.clear()
            return self._key_number

    
    def test(self, interval: float = 0.1):
        """Display live MIDI controller values and MIDI key presses. Stop with Ctrl+C."""

        from time import sleep

        if not self.available:
            print(self.error or "MIDI input is unavailable.")
            return

        if interval <= 0:
            raise ValueError("Interval must be greater than zero.")

        previous = None
        last_key = None

        print(f"Listening to: {self.port_name}")
        print("Move the MIDI knobs or press MIDI keys (Ctrl+C to stop).\n")

        try:
            while self.available:
                current = tuple(self.values())
                key = self.read_key()

                if key is not None:
                    last_key = key

                if current != previous or key is not None:
                    display = " | ".join(
                        f"CC{cc}: {value:3d}"
                        for cc, value in zip(self.CONTROLLERS, current)
                    )

                    if last_key is not None:
                        display += f" | Note: {last_key}"
                    else:
                        display += " | Note: -"

                    print(f"\r{display}", end="", flush=True)
                    previous = current

                sleep(interval)

        except KeyboardInterrupt:
            print("\nMIDI test stopped.")

