# Audio code index (T10 pre-filter)

Local-only source: `decompiled/Assembly-CSharp/` and `Assembly-CSharp-firstpass/` (693 .cs files). No code is copied here; descriptions are written by hand. Reproduce the hit list with `tools/code/prefilter.sh <decompiled-dir>`.

Vendor packages are excluded from the hit list: CameraFilterPack, TextMesh Pro examples, SoftMasking, ES3 save library, Benchmark, Shadow/Glitch matches. Several game-side scripts are `Demo*`, `FPE*` and `FirstPersonAIO`, which look like third-party asset-pack code. Check the origin before any reuse. This list is a pre-filter, not an analysis.

Kinds: mic, footstep, ambience, voice/subtitle, scare, ui, music, phone, generic-play, settings, other. A `phone` row has no audio call; it is listed because phone state gates audio.

## 1. Relevant methods

| file (rel. decompiled/) | class | method | line | kind | description |
|---|---|---|---|---|---|
| Assembly-CSharp/micInput.cs | micInput | InitMic | 19 | mic | Starts recording on `Microphone.devices[0]` (first listed device) as a looping 44.1 kHz, 999 s buffer; the read position is taken from the default device (M§3). |
| Assembly-CSharp/micInput.cs | micInput | OnEnable | 55 | mic | Calls InitMic when the component is enabled. |
| Assembly-CSharp/micInput.cs | micInput | Update | 50 | mic | Each frame stores the current mic level (LevelMax) in a static field MicLoudness. |
| Assembly-CSharp/micInput.cs | micInput | LevelMax | 33 | mic | Scans the last 128 mic samples and returns the largest squared value as a loudness estimate. |
| Assembly-CSharp/micInput.cs | micInput | StopMicrophone | 24 | mic | Ends microphone capture. |
| Assembly-CSharp/micInput.cs | micInput | OnDisable | 63 | mic | Stops the microphone when the component is disabled. |
| Assembly-CSharp/micInput.cs | micInput | OnDestroy | 68 | mic | Stops the microphone when the object is destroyed. |
| Assembly-CSharp/micInput.cs | micInput | OnApplicationFocus | 80 | mic | Stops the microphone when the application loses focus. |
| Assembly-CSharp/micProcess.cs | micProcess | Update | 30 | mic | Converts MicLoudness to dB, remaps it to 0-1 and moves a UI slider each frame (visual mic meter). |
| Assembly-CSharp/openBlinds.cs | openBlinds | Update | 63 | mic | Reads MicLoudness in dB; a level inside a narrow window (-20 to 1 dB) triggers SeenHelloGrandpa. Also plays the `eerie` clip once (not a loop) on a set condition (crouch-look, M§3). |
| Assembly-CSharp/openBlinds.cs | openBlinds | OnTriggerEnter | 118 | generic-play | Stops the blind sound and plays the blind-up one-shot at blindVolume when the player reaches the blinds. |
| Assembly-CSharp/openBlinds.cs | openBlinds | OnTriggerExit | 131 | generic-play | Plays the blind-down one-shot when the player leaves the trigger. |
| Assembly-CSharp/openBlinds.cs | openBlinds | DoStare | 86 | scare | Plays a short 'little scared' one-shot on the player audio source. |
| Assembly-CSharp/openBlinds.cs | openBlinds | SeenHelloGrandpa | 104 | scare | Stops the grandfather figure's audio and starts the 'horror built' source (sighting payoff). |
| Assembly-CSharp/UnityStandardAssets.Characters.FirstPerson/FirstPersonController.cs | FirstPersonController | PlayFootStepAudio | 196 | footstep | When grounded and enableMovementSounds is on, plays a random step clip and swaps the used clip to the front of the array so it is not repeated. |
| Assembly-CSharp/UnityStandardAssets.Characters.FirstPerson/FirstPersonController.cs | FirstPersonController | PlayJumpSound | 174 | footstep | Plays the jump clip on the controller AudioSource when movement sounds are enabled. |
| Assembly-CSharp/UnityStandardAssets.Characters.FirstPerson/FirstPersonController.cs | FirstPersonController | PlayLandingSound | 132 | footstep | Plays the landing clip on the controller AudioSource when movement sounds are enabled. |
| Assembly-CSharp/UnityStandardAssets.Characters.FirstPerson/FirstPersonController.cs | FirstPersonController | ProgressStepCycle | 183 | footstep | Advances the step timer and calls PlayFootStepAudio. |
| Assembly-CSharp/FirstPersonAIO.cs | FirstPersonAIO | FixedUpdate | 542 | footstep | Chooses a step clip set from the ground surface (physics or renderer material mapping) and plays step, land and jump one-shots at Volume/10; gated by enableAudioSFX. |
| Assembly-CSharp/FirstPersonAIO.cs | FirstPersonAIO | Start | 377 | settings | Adds an AudioSource to the player if none exists and caches it. |
| Assembly-CSharp/footstepsTrigger.cs | footstepsTrigger | OnTriggerEnter | 13 | footstep | Starts a scripted footsteps AudioSource when the player enters the trigger. |
| Assembly-CSharp/horrorEventsHandler.cs | horrorEventsHandler | Update | 128 | footstep | Once the player is in the room and the shatter has happened, starts the intruder footsteps source and slides it toward the player; also plays a floor creak. |
| Assembly-CSharp/horrorEventsHandler.cs | horrorEventsHandler | CallingShatter | 217 | scare | Plays the glass-shatter source and disables the jumpscare objects. |
| Assembly-CSharp/horrorEventsHandler.cs | horrorEventsHandler | doorBellIni | 244 | generic-play | Picks a random delay before the doorbell rings: `Random.Range(12, 24)` on integers = 12-23 s (KS§5.3). |
| Assembly-CSharp/horrorEventsHandler.cs | horrorEventsHandler | PlayDoorBell | 262 | generic-play | Plays the doorbell source. |
| Assembly-CSharp/horrorEventsHandler.cs | horrorEventsHandler | Ending | 272 | music | Plays the ending music source, stops the audio list sources and sets the Ended flag. |
| Assembly-CSharp/DemoSlidingDoorScript.cs | DemoSlidingDoorScript | Update | 68 | generic-play | Calls Play() on the door AudioSource when the sliding door starts or ends its move (demo prop). |
| Assembly-CSharp/soundManager.cs | soundManager | Start | 17 | ambience | Sets the ambience source to the initial volume and sets every door source to the global door volume. |
| Assembly-CSharp/audioControl.cs | audioControl | OnTriggerStay | 36 | ambience | While inside a room trigger, sets the ambience volume to the initial or max value depending on the linked door's open/closed state, or always max if `keepMaxOnTrigger` (KS§4.2). |
| Assembly-CSharp/bedSwitchDark.cs | bedSwitchDark | Start | 57 | ambience | At scene start, runs a fade and then plays the horror-builder and ambience sources. |
| Assembly-CSharp/bedSwitchDark.cs | bedSwitchDark | fadeWait | 91 | ambience | Bed interaction coroutine: fades to black, plays the horror-builder and ambience sources, then fades back in. |
| Assembly-CSharp/alarmSoundFadeIn.cs | alarmSoundFadeIn | Start | 16 | ambience | Caches the alarm AudioSource and starts the fade-in. |
| Assembly-CSharp/alarmSoundFadeIn.cs | alarmSoundFadeIn | FadeInAlarm | 47 | ambience | Public entry point that starts the alarm fade-in coroutine (also hooked to sceneStarted). |
| Assembly-CSharp/alarmSoundFadeIn.cs | alarmSoundFadeIn | FadeIn | 37 | ambience | Raises the alarm volume step by step until it reaches alarmVolume. |
| Assembly-CSharp/tvScript.cs | tvScript | Update | 75 | generic-play | Swaps the TV source clip between on and off sounds and plays it when the TV toggles. |
| Assembly-CSharp/sleepCamRaycast.cs | sleepCamRaycast | Update | 50 | generic-play | Stops the alarm clock source and plays the alarm-off one-shot at 0.5 when the player dismisses it. |
| Assembly-CSharp/Oven.cs | Oven | Update | 66 | generic-play | Plays the `oven` clip on the stove source and `oven start` on the stove's first child (`Stove/ding`); the `Stove/click` source is never used (KS§3). |
| Assembly-CSharp/Oven.cs | Oven | FoodCooked | 116 | generic-play | Plays `oven ding` on the stove's first child (`Stove/ding`) when the food is cooked; the `Stove/click` source is never used (KS§3). |
| Assembly-CSharp/food.cs | food | Update | 111 | generic-play | Plays the plastic-drop one-shot and the food sound; plays the burp one-shot when eaten (state flag set to FoodDone). |
| Assembly-CSharp/food.cs | food | FoodAte | 210 | generic-play | Removes the food sound source when the food is eaten. |
| Assembly-CSharp/sink.cs | sink | Update | 39 | generic-play | Plays `foodHereSound` once via `Play()` when the empty plate is put in the sink (KS§3). |
| Assembly-CSharp/waterBottle.cs | waterBottle | Update | 76 | generic-play | On interaction, picks a random bottle-drop or drinking clip and plays it; sets DrankWater when drunk. |
| Assembly-CSharp/radio.cs | radio | Update | 54 | generic-play | Plays the radio clips in sequence (first, second, third) by a first-time-state flag and stops the loop when off; sets radio state flags. |
| Assembly-CSharp/radio.cs | radio | playClick | 92 | generic-play | Plays one of three random click one-shots on the click source. |
| Assembly-CSharp/DemoRadioComplexScript.cs | DemoRadioComplexScript | activate | 93 | generic-play | Plays the switch sound and starts or stops the radio loop (demo prop). |
| Assembly-CSharp/DemoRadioSimpleScript.cs | DemoRadioSimpleScript | activate | 19 | generic-play | Stops or plays the radio source on activation (demo prop). |
| Assembly-CSharp/DemoCabinetInteractionScript.cs | DemoCabinetInteractionScript | activate | 28 | generic-play | Sets the open or close clip and plays it (demo prop). |
| Assembly-CSharp/DemoToiletSeatScript.cs | DemoToiletSeatScript | activate | 28 | generic-play | Sets the seat-up or seat-down clip and plays it (demo prop). |
| Assembly-CSharp/DemoToiletFlushScript.cs | DemoToiletFlushScript | activate | 22 | generic-play | Plays the flush sound (demo prop). |
| Assembly-CSharp/DemoDoorCardScannerScript.cs | DemoDoorCardScannerScript | activate | 95 | generic-play | Plays the unlock-success or unlock-failure clip (demo prop). |
| Assembly-CSharp/DemoSwitchActivationScript.cs | DemoSwitchActivationScript | activate | 61 | generic-play | Plays the parent source on a switch press (demo prop). |
| Assembly-CSharp/DemoSwitchActivationScript.cs | DemoSwitchActivationScript | Update | 46 | generic-play | Waits for the switch sound to finish before ending the button action. |
| Assembly-CSharp/DemoIdolPickupScript.cs | DemoIdolPickupScript | Update | 95 | generic-play | Plays the trap-start clip once and the trap-release clip once on the trigger plate. |
| Assembly-CSharp/DemoIdolPickupScript.cs | DemoIdolPickupScript | doPickupPutdown | 128 | generic-play | Plays the stone-scrape clip on the trigger plate when it is not already playing. |
| Assembly-CSharp/DemoLevelBoxTriggerIndicator.cs | DemoLevelBoxTriggerIndicator | OnTriggerStay | 43 | scare | Sets the alarm clip and plays it while the player is inside the trigger. |
| Assembly-CSharp/DemoLevelBoxTriggerIndicator.cs | DemoLevelBoxTriggerIndicator | Update | 33 | generic-play | Destroys the object only after the alarm source has stopped. |
| Assembly-CSharp/carScript.cs | carScript | StartCar | 18 | generic-play | Starts the car AudioSource. |
| Assembly-CSharp/quadPlay.cs | quadPlay | Start | 11 | other | Loops and plays the MovieTexture on the renderer material (video playback; audio track not confirmed). |
| Assembly-CSharp/postVHSPro.cs | postVHSPro | CreateMaterials | 225 | other | Plays a MovieTexture used as a bypass texture for the VHS post effect (video, not a sound source). |
| Assembly-CSharp/Door.cs | Door | OpenDoor | 35 | generic-play | Plays the door-open animation and one-shot. |
| Assembly-CSharp/Door.cs | Door | CloseDoor | 42 | generic-play | Plays the door-close animation and one-shot. |
| Assembly-CSharp/Door.cs | Door | Update | 58 | generic-play | On door use, plays open or close one-shots and, on some doors, a random hesitation voice clip on the player source at 0.3. |
| Assembly-CSharp/DoorRef.cs | DoorRef | Update | 52 | generic-play | Plays the refrigerator door open or close one-shots and sets the RefDoorOpen flag. |
| Assembly-CSharp/DoorHelloGrandpa.cs | DoorHelloGrandpa | Update | 74 | generic-play | Plays the door open or close one-shots; on use plays a random hesitation voice clip; notifies the jumpscare cube when the door opens. |
| Assembly-CSharp/audioList.cs | audioList | getHesitation | 19 | voice/subtitle | Returns a random clip from the hesitation list (player voice hesitation). |
| Assembly-CSharp/bookClickDetector.cs | bookClickDetector | Update | 57 | voice/subtitle | Plays the 'hm' or 'hah' one-shot at 0.2 on the book click, depending on the food and homework state. |
| Assembly-CSharp/invaderSeenFromParents.cs | invaderSeenFromParents | StillLooking | 67 | scare | When the player keeps looking, sets the InvaderSeen1 flag and plays the invader audio source. |
| Assembly-CSharp/parentsRoomGrandpa.cs | parentsRoomGrandpa | Update | 47 | scare | Plays its own source and stops every source in the audios array. |
| Assembly-CSharp/parentsRoomGrandpa.cs | parentsRoomGrandpa | OnCollisionEnter | 62 | scare | On contact, disables the phone and plays the eerie drone and the death sound. |
| Assembly-CSharp/jumpscareCube.cs | jumpscareCube | Update | 61 | scare | When the player stands on the door in view and the cube is armed, starts the jumpscare (a debug print also stays in place). |
| Assembly-CSharp/jumpscareCube.cs | jumpscareCube | DoorOpened | 73 | scare | Stops all listed audio sources and starts the jumpscare coroutine. |
| Assembly-CSharp/jumpscareCube.cs | jumpscareCube | jumpscare | 103 | scare | Waits jumpscareWaitTime, then arms the cube (jumpscareReady). |
| Assembly-CSharp/jumpscareCube.cs | jumpscareCube | Delay | 84 | scare | Plays jumpscare sound 1, disables the phone, starts the eerie drone and turns on the jumpscare light. |
| Assembly-CSharp/FPEInteractionManagerScript.cs | FPEInteractionManagerScript | playNewAudioDiary | 756 | voice/subtitle | Stops the current diary, loads the new diary clip into the diary player at volume 1, plays it and sets the on-screen title. |
| Assembly-CSharp/FPEInteractionManagerScript.cs | FPEInteractionManagerScript | hideAudioDiaryTitle | 776 | voice/subtitle | Clears the current diary and playing flags (the title is hidden). |
| Assembly-CSharp/FPEInteractionManagerScript.cs | FPEInteractionManagerScript | Update | 621 | voice/subtitle | While a diary plays: skip-with-X stops it, the title animates, and when the diary ends (or is skipped) the volume fades out in 0.1 steps and the player stops. |
| Assembly-CSharp/FPEInteractionManagerScript.cs | FPEInteractionManagerScript | openJournal | 788 | ui | Plays the journal-open sound on the journal SFX source. |
| Assembly-CSharp/FPEInteractionManagerScript.cs | FPEInteractionManagerScript | nextJournalPage | 815 | ui | Plays the page-turn sound. |
| Assembly-CSharp/FPEInteractionManagerScript.cs | FPEInteractionManagerScript | previousJournalPage | 830 | ui | Plays the page-turn sound. |
| Assembly-CSharp/FPEInteractionManagerScript.cs | FPEInteractionManagerScript | closeJournal | 836 | ui | Plays the journal-close sound unless playSound is false. |
| Assembly-CSharp/FPEInteractionManagerScript.cs | FPEInteractionManagerScript | Start | 217 | ui | Sets up the diary title label and closes the journal silently. |
| Assembly-CSharp/FPEInteractableAudioDiaryScript.cs | FPEInteractableAudioDiaryScript | discoverObject | 39 | voice/subtitle | Hands this diary object to the interaction manager, which plays its clip. |
| Assembly-CSharp/FPEInteractableAudioDiaryScript.cs | FPEInteractableAudioDiaryScript | stopAudioDiary | 43 | voice/subtitle | Replaces the interaction string with the post-playback string when a string is set. No audio call. |
| Assembly-CSharp/FPEInteractablePickupScript.cs | FPEInteractablePickupScript | Awake | 77 | settings | Creates the AudioSource checks and loads the generic pickup, put-back and impact clips from Resources when none are assigned. |
| Assembly-CSharp/FPEInteractablePickupScript.cs | FPEInteractablePickupScript | OnCollisionEnter | 129 | generic-play | Plays a random impact clip with volume from the impact velocity (min 0.5) when the object hits something and the cooldown has passed. |
| Assembly-CSharp/FPEInteractablePickupScript.cs | FPEInteractablePickupScript | doPickupPutdown | 147 | generic-play | Plays a random pick-up or put-back clip at volume 1, stopping the previous sound first. |
| Assembly-CSharp/FPEInteractablePickupScript.cs | FPEInteractablePickupScript | Update | 109 | generic-play | Counts down the impact cooldown and checks whether a put-back sound has finished. |
| Assembly-CSharp/FPEInteractableInventoryItemScript.cs | FPEInteractableInventoryItemScript | Awake | 30 | settings | Checks the AudioSource requirement, sets loop and playOnAwake off and loads the generic inventory-get clip from Resources. |
| Assembly-CSharp/FPEInteractableInventoryItemScript.cs | FPEInteractableInventoryItemScript | consumeInventoryItem | 83 | generic-play | Assigns the inventory-get clip and plays it when the item is taken. |
| Assembly-CSharp/FPEInteractableInventoryItemScript.cs | FPEInteractableInventoryItemScript | Update | 51 | generic-play | Destroys the item object once its sound has finished. |
| Assembly-CSharp/tvScript.cs | tvScript | Start | 40 | settings | Caches the TV AudioSource. |
| Assembly-CSharp/EnableSound.cs | EnableSound | Update | 16 | settings | Toggles the enabled state of its AudioSource on input. |
| Assembly-CSharp/showThisSub.cs | showThisSub | ShowSub | 23 | voice/subtitle | Shows a subtitle string (text only, no audio). |
| Assembly-CSharp/showThisSub.cs | showThisSub | ShowSubAndClose | 33 | voice/subtitle | Shows a subtitle string for a set time, then closes it (text only, no audio). |
| Assembly-CSharp/phone.cs | phone | phoneNoUse | 79 | voice/subtitle | Fades to black, shows a subtitle line about the phone and fades back in (text only). |
| Assembly-CSharp/phone.cs | phone | Update | 39 | phone | Starts the no-use phone coroutine or sets the TalkedToMom flag based on PlayerPrefs (no audio). |
| Assembly-CSharp/escPhone.cs | escPhone | Update | 52 | phone | Shows or hides the phone canvas and sets MomAlertSeen based on PlayerPrefs (no audio). |
| Assembly-CSharp/callMumNotificationAleart.cs | callMumNotificationAleart | OnTriggerEnter | 25 | phone | Sets the MomAlerted flag when the player enters the trigger after drinking water (no audio). |
| Assembly-CSharp/notifCaller.cs | notifCaller | MumAlert2 | 182 | phone | Sets the MomAlerted2 flag (no audio). Phone notification logic only. |

Row counts per kind: generic-play 37, scare 11, mic 10, voice/subtitle 10, footstep 7, ambience 7, settings 5, ui 5, phone 4, other 2, music 1. Total rows: 99.

## 2. Files with the most audio logic (top 15 by relevant lines)

Counts audio hit lines per file, excluding field declarations and Header/Tooltip/RequireComponent attributes.

| rank | file | relevant lines |
|---|---|---|
| 1 | Assembly-CSharp/FPEInteractionManagerScript.cs | 46 |
| 2 | Assembly-CSharp/FPEInteractablePickupScript.cs | 43 |
| 3 | Assembly-CSharp/FirstPersonAIO.cs | 30 |
| 4 | Assembly-CSharp/UnityStandardAssets.Characters.FirstPerson/FirstPersonController.cs | 18 |
| 5 | Assembly-CSharp/food.cs | 13 |
| 6 | Assembly-CSharp/FPEInteractableInventoryItemScript.cs | 13 |
| 7 | Assembly-CSharp/DemoIdolPickupScript.cs | 13 |
| 8 | Assembly-CSharp/horrorEventsHandler.cs | 13 |
| 9 | Assembly-CSharp/openBlinds.cs | 12 |
| 10 | Assembly-CSharp/radio.cs | 12 |
| 11 | Assembly-CSharp/waterBottle.cs | 11 |
| 12 | Assembly-CSharp/Oven.cs | 11 |
| 13 | Assembly-CSharp/micInput.cs | 9 |
| 14 | Assembly-CSharp/bookClickDetector.cs | 8 |
| 15 | Assembly-CSharp/DemoRadioComplexScript.cs | 8 |

## 3. Serialized audio fields per class (names only)

- **DemoCabinetInteractionScript** (Assembly-CSharp/DemoCabinetInteractionScript.cs): AudioClip: cabinetOpen, cabinetClose
- **DemoDoorCardScannerScript** (Assembly-CSharp/DemoDoorCardScannerScript.cs): AudioClip: doorUnlockFailure, doorUnlockSuccess
- **DemoIdolPickupScript** (Assembly-CSharp/DemoIdolPickupScript.cs): AudioClip: stoneScrape, trapStartSound, trapReleaseSound
- **DemoLevelBoxTriggerIndicator** (Assembly-CSharp/DemoLevelBoxTriggerIndicator.cs): AudioClip: alarmSound
- **DemoRadioComplexScript** (Assembly-CSharp/DemoRadioComplexScript.cs): AudioClip: switchOn, switchOff
- **DemoToiletSeatScript** (Assembly-CSharp/DemoToiletSeatScript.cs): AudioClip: toiletSeatUp, toiletSeatDown
- **Door** (Assembly-CSharp/Door.cs): AudioSource: doorSource; AudioClip: doorOpen, doorClose
- **DoorHelloGrandpa** (Assembly-CSharp/DoorHelloGrandpa.cs): AudioSource: doorSource; AudioClip: doorOpen, doorClose
- **DoorRef** (Assembly-CSharp/DoorRef.cs): AudioSource: doorSource; AudioClip: doorOpen, doorClose
- **EnableSound** (Assembly-CSharp/EnableSound.cs): AudioSource: pSound
- **FPEInteractableAudioDiaryScript** (Assembly-CSharp/FPEInteractableAudioDiaryScript.cs): AudioClip: audioDiaryClip
- **FPEInteractableInventoryItemScript** (Assembly-CSharp/FPEInteractableInventoryItemScript.cs): AudioClip: inventoryGetSound
- **FPEInteractablePickupScript** (Assembly-CSharp/FPEInteractablePickupScript.cs): AudioClip[]: pickupSounds, putBackSounds, impactSounds
- **FPEInteractionManagerScript** (Assembly-CSharp/FPEInteractionManagerScript.cs): AudioClip: journalOpen, journalClose, journalPageTurn
- **FirstPersonAIO** (Assembly-CSharp/FirstPersonAIO.cs): List<AudioClip>: currentClipSet, woodClipSet, metalAndGlassClipSet, grassClipSet, dirtAndGravelClipSet, rockAndConcreteClipSet, mudClipSet, customClipSet, footStepSounds; AudioSource: audioSource; AudioClip: jumpSound, landSound
- **Oven** (Assembly-CSharp/Oven.cs): AudioClip: clip1, ovenDing, ovenStart, ovenTake; AudioSource: audioSource, clickSource
- **FirstPersonController** (Assembly-CSharp/UnityStandardAssets.Characters.FirstPerson/FirstPersonController.cs): AudioClip[]: m_FootstepSounds; AudioClip: m_JumpSound, m_LandSound; AudioSource: m_AudioSource
- **alarmSoundFadeIn** (Assembly-CSharp/alarmSoundFadeIn.cs): AudioSource: audioSrc
- **audioControl** (Assembly-CSharp/audioControl.cs): AudioSource: ambienceSound
- **audioList** (Assembly-CSharp/audioList.cs): AudioClip[]: hesitation; AudioClip: randHesitation
- **bedSwitchDark** (Assembly-CSharp/bedSwitchDark.cs): AudioSource: ambience, horrorBuilder
- **bookClickDetector** (Assembly-CSharp/bookClickDetector.cs): AudioSource: source; AudioClip: hm, hah
- **food** (Assembly-CSharp/food.cs): AudioClip: burp, plasticDrop; AudioSource: burpAS
- **footstepsTrigger** (Assembly-CSharp/footstepsTrigger.cs): AudioSource: footstepsAS
- **homeworkDesk** (Assembly-CSharp/homeworkDesk.cs): AudioSource: source
- **horrorEventsHandler** (Assembly-CSharp/horrorEventsHandler.cs): AudioSource: glassShatter, doorbell, endingMusic; AudioSource[]: audios, array
- **invaderSeenFromParents** (Assembly-CSharp/invaderSeenFromParents.cs): AudioSource: audioS
- **jumpscareCube** (Assembly-CSharp/jumpscareCube.cs): AudioSource[]: audios, array; AudioSource: audioSource, eerie; AudioClip: jumpscareSound1, jumpscareSound2, glitchBeforeQuit
- **micInput** (Assembly-CSharp/micInput.cs): AudioClip: _clipRecord
- **openBlinds** (Assembly-CSharp/openBlinds.cs): AudioSource: blindSound, horrorBuilt, playerAudioSource, eerie; AudioClip: upSound, downSound, littleScared, eerieSound
- **parentsRoomGrandpa** (Assembly-CSharp/parentsRoomGrandpa.cs): AudioSource[]: audios, array; AudioClip: glitchBeforeQuit; AudioSource: eerie, deathSound
- **radio** (Assembly-CSharp/radio.cs): AudioClip: clip1, clip2, clip3, click1, click2, click3; AudioSource: audioSource, clickSource
- **sink** (Assembly-CSharp/sink.cs): AudioClip: clip1; AudioSource: audioSource
- **sleepCamRaycast** (Assembly-CSharp/sleepCamRaycast.cs): AudioClip: alarmOffSound
- **soundManager** (Assembly-CSharp/soundManager.cs): AudioSource: ambienceSound; AudioSource[]: doorsAudioSource, array
- **tvScript** (Assembly-CSharp/tvScript.cs): AudioClip: tvOn, tvOff; AudioSource: audioSource
- **waterBottle** (Assembly-CSharp/waterBottle.cs): AudioClip: drinkingAudio1, drinkingAudio2, bottleDropAudio1, bottleDropAudio2, bottleDropAudio3; AudioSource: thisAS
