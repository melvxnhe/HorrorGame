#!/usr/bin/env python3
"""Writes Assets/Game/Resources/GameControls.inputactions (Phase C, PLAN 1 #4/#5, RESEARCH_PHONE_INTERACTION R1).
Deterministic: ids are uuid5 of the action / binding path, so re-running gives the same file."""
import json, uuid, pathlib
NS = uuid.UUID('6a1f0c55-0d1e-4c8e-9d7e-3b2f0a9c1d42')
def uid(s): return str(uuid.uuid5(NS, s))
def act(m, name, typ='Button', ctl='', initial=False):
    return {"name": name, "type": typ, "id": uid(m+'/'+name), "expectedControlType": ctl, "processors": "", "interactions": "", "initialStateCheck": initial}
def bind(m, action, path, groups='Keyboard&Mouse', name='', comp=False, part=False, inter=''):
    return {"name": name, "id": uid(m+'/'+action+'/'+path+'/'+name), "path": path, "interactions": inter, "processors": "",
            "groups": groups, "action": action, "isComposite": comp, "isPartOfComposite": part}
def wasd(m, action):
    out = [bind(m, action, '2DVector', name='WASD', comp=True, groups='')]
    for part, key in [('up','<Keyboard>/w'),('down','<Keyboard>/s'),('left','<Keyboard>/a'),('right','<Keyboard>/d')]:
        out.append(bind(m, action, key, name=part, part=True))
    out.append(bind(m, action, '<Gamepad>/leftStick', groups='Gamepad'))
    return out
maps = []
m = 'Player'
acts = [act(m,'Move','Value','Vector2',True), act(m,'Look','Value','Vector2'), act(m,'Sprint'), act(m,'Crouch'), act(m,'Interact'),
        act(m,'Phone'), act(m,'App1'), act(m,'App2'), act(m,'App3'), act(m,'App4'), act(m,'Pockets'), act(m,'Read'), act(m,'Back'), act(m,'Pause'),
        act(m,'Zoom','Value','Axis'), act(m,'Drag'), act(m,'AppPrev'), act(m,'AppNext'),
        act(m,'PhoneScroll','Value','Axis'), act(m,'PhoneSelect'), act(m,'PhoneFocus')]
b = wasd(m,'Move') + [
    bind(m,'Look','<Mouse>/delta'), bind(m,'Look','<Gamepad>/rightStick',groups='Gamepad'),
    bind(m,'Sprint','<Keyboard>/leftShift'), bind(m,'Sprint','<Gamepad>/leftStickPress',groups='Gamepad'),
    bind(m,'Crouch','<Keyboard>/c'), bind(m,'Crouch','<Gamepad>/rightStickPress',groups='Gamepad'),
    bind(m,'Interact','<Keyboard>/e'), bind(m,'Interact','<Mouse>/leftButton'), bind(m,'Interact','<Gamepad>/buttonSouth',groups='Gamepad'),
    bind(m,'Phone','<Keyboard>/tab'), bind(m,'Phone','<Mouse>/middleButton'), bind(m,'Phone','<Gamepad>/buttonNorth',groups='Gamepad'),
    bind(m,'App1','<Keyboard>/1'), bind(m,'App2','<Keyboard>/2'), bind(m,'App3','<Keyboard>/3'), bind(m,'App4','<Keyboard>/4'),
    bind(m,'Pockets','<Keyboard>/i'), bind(m,'Pockets','<Gamepad>/select',groups='Gamepad'),
    bind(m,'Read','<Keyboard>/r'), bind(m,'Read','<Gamepad>/buttonWest',groups='Gamepad'),
    bind(m,'Back','<Mouse>/rightButton'), bind(m,'Back','<Keyboard>/q'), bind(m,'Back','<Gamepad>/buttonEast',groups='Gamepad'),
    bind(m,'Pause','<Keyboard>/escape'), bind(m,'Pause','<Gamepad>/start',groups='Gamepad'),
    bind(m,'Zoom','<Mouse>/scroll/y'), bind(m,'Drag','<Mouse>/leftButton'),
    # gamepad phone / inspect (review C1-A finding 3): shoulders switch apps while the phone is up, the triggers zoom
    # (RT in, LT out; the map steps a level per pull, inspect zooms continuously). Inspect rotation on the pad reads the right
    # stick through Look (InspectView), not Drag: a stick on Drag would also "click" GameUiList rows under the mouse pointer.
    bind(m,'AppPrev','<Gamepad>/leftShoulder',groups='Gamepad'), bind(m,'AppNext','<Gamepad>/rightShoulder',groups='Gamepad'),
    bind(m,'Zoom','1DAxis',name='Triggers',comp=True,groups=''),
    bind(m,'Zoom','<Gamepad>/leftTrigger',name='negative',part=True,groups='Gamepad'),
    bind(m,'Zoom','<Gamepad>/rightTrigger',name='positive',part=True,groups='Gamepad'),
    # Town life M1 (Design/TownLife/BUILD_PROMPT.md 5.1, DECISIONS TL-8): the phone in hand while walking. The wheel scrolls the
    # phone (the pad's right stick looks around, so the pad scrolls with the d-pad); left mouse / Enter / pad A select; holding
    # right mouse / the pad's left trigger brings the phone up close (Focus = the old Use state).
    bind(m,'PhoneScroll','<Mouse>/scroll/y'), bind(m,'PhoneScroll','<Gamepad>/dpad/y',groups='Gamepad'),
    bind(m,'PhoneSelect','<Mouse>/leftButton'), bind(m,'PhoneSelect','<Keyboard>/enter'), bind(m,'PhoneSelect','<Gamepad>/buttonSouth',groups='Gamepad'),
    # V holds it as well, for players without a mouse button to spare (03-12); the Controls row changes V, the right button stays (02-11).
    bind(m,'PhoneFocus','<Mouse>/rightButton'), bind(m,'PhoneFocus','<Keyboard>/v'), bind(m,'PhoneFocus','<Gamepad>/leftTrigger',groups='Gamepad'),
]
maps.append({"name": m, "id": uid(m), "actions": acts, "bindings": b})
# Bike (Design/Bike/BUILD_PROMPT.md 6.8, DECISIONS BK-10): the Ride map is read only while the player is on the bike (BikeRider);
# Look, Phone and Pause stay in the Player map (one binding each, shared). Pedal / Brake are axes so the pad triggers pedal and brake
# by how far they are pulled; the keys give 1. Bell is not middle mouse (that is Phone).
# Stick: the pad's left stick up pedals and down brakes too, as it walks (R2P-5, FR-245). An action of its own, not more bindings of
# Pedal / Brake: of two pad controls on one action only the one pushed further counts, before BikeRider's wide dead zone.
m = 'Ride'
acts = [act(m,'Pedal','Value','Axis'), act(m,'Brake','Value','Axis'), act(m,'Steer','Value','Axis'), act(m,'PedalHard'), act(m,'Bell'),
        act(m,'Dismount'), act(m,'Mode'), act(m,'Stick','Value','Axis')]
b = [bind(m,'Pedal','<Keyboard>/w'), bind(m,'Pedal','<Keyboard>/upArrow'), bind(m,'Pedal','<Gamepad>/rightTrigger',groups='Gamepad'),
     bind(m,'Brake','<Keyboard>/s'), bind(m,'Brake','<Keyboard>/downArrow'), bind(m,'Brake','<Gamepad>/leftTrigger',groups='Gamepad'),
     bind(m,'Steer','1DAxis',name='Keys',comp=True,groups=''),
     bind(m,'Steer','<Keyboard>/a',name='negative',part=True), bind(m,'Steer','<Keyboard>/d',name='positive',part=True),
     bind(m,'Steer','1DAxis',name='Arrows',comp=True,groups=''),
     bind(m,'Steer','<Keyboard>/leftArrow',name='negative',part=True), bind(m,'Steer','<Keyboard>/rightArrow',name='positive',part=True),
     bind(m,'Steer','<Gamepad>/leftStick/x',groups='Gamepad'),
     bind(m,'PedalHard','<Keyboard>/leftShift'), bind(m,'PedalHard','<Gamepad>/leftStickPress',groups='Gamepad'),
     bind(m,'Bell','<Keyboard>/f'), bind(m,'Bell','<Mouse>/backButton'), bind(m,'Bell','<Gamepad>/rightShoulder',groups='Gamepad'),
     bind(m,'Dismount','<Keyboard>/e'), bind(m,'Dismount','<Gamepad>/buttonSouth',groups='Gamepad'),
     # Rental e-scooter (Design/Scooter/BUILD_PROMPT.md SC1): pavement mode 6 km/h on/off, only while stopped. The bike ignores it.
     bind(m,'Mode','<Keyboard>/m'), bind(m,'Mode','<Gamepad>/dpad/down',groups='Gamepad'),
     bind(m,'Stick','<Gamepad>/leftStick/y',groups='Gamepad')]
maps.append({"name": m, "id": uid(m), "actions": acts, "bindings": b})
m = 'UI'
acts = [act(m,'Navigate','PassThrough','Vector2'), act(m,'Submit'), act(m,'Cancel'), act(m,'Point','PassThrough','Vector2'),
        act(m,'Click','PassThrough','Button'), act(m,'ScrollWheel','PassThrough','Vector2'), act(m,'RightClick','PassThrough','Button'), act(m,'MiddleClick','PassThrough','Button')]
b = [bind(m,'Navigate','<Gamepad>/leftStick',groups='Gamepad'), bind(m,'Navigate','<Gamepad>/dpad',groups='Gamepad'),
     bind(m,'Navigate','2DVector',name='Keys',comp=True,groups='')] + \
    [bind(m,'Navigate',k,name=p,part=True) for p,k in [('up','<Keyboard>/upArrow'),('down','<Keyboard>/downArrow'),('left','<Keyboard>/leftArrow'),('right','<Keyboard>/rightArrow')]] + [
     bind(m,'Submit','<Keyboard>/enter'), bind(m,'Submit','<Keyboard>/space'), bind(m,'Submit','<Gamepad>/buttonSouth',groups='Gamepad'),
     bind(m,'Cancel','<Keyboard>/escape'), bind(m,'Cancel','<Gamepad>/buttonEast',groups='Gamepad'),
     bind(m,'Point','<Mouse>/position'), bind(m,'Click','<Mouse>/leftButton'), bind(m,'ScrollWheel','<Mouse>/scroll'),
     bind(m,'RightClick','<Mouse>/rightButton'), bind(m,'MiddleClick','<Mouse>/middleButton')]
maps.append({"name": m, "id": uid(m), "actions": acts, "bindings": b})
asset = {"version": 1, "name": "GameControls", "maps": maps, "controlSchemes": [
    {"name": "Keyboard&Mouse", "bindingGroup": "Keyboard&Mouse", "devices": [{"devicePath": "<Keyboard>", "isOptional": False, "isOR": False}, {"devicePath": "<Mouse>", "isOptional": False, "isOR": False}]},
    {"name": "Gamepad", "bindingGroup": "Gamepad", "devices": [{"devicePath": "<Gamepad>", "isOptional": False, "isOR": False}]}]}
out = pathlib.Path(__file__).resolve().parents[2] / 'Assets/Game/Resources/GameControls.inputactions'
out.write_text(json.dumps(asset, indent=4) + '\n')
print('wrote', out)
