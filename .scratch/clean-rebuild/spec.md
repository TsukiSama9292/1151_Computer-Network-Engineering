# Spec: 1151 Wi-Fi 安全性報告 — 乾淨重建（案例章節影片與 .pkt）

Status: ready-for-agent

## Problem Statement

The existing 1151 Computer Network Engineering final-report deliverables answer the assignment's four required questions in narration and slides, and their Packet Tracer configurations can be inspected. However, the student cannot reproduce the work from the delivered video: the current film is mostly static slides and concept-animation cards, contains no footage of adding devices, connecting them, or configuring wireless security, and its only real-operation footage is a few ping-terminal clips plus small screenshots. The delivered Packet Tracer files are also not clean: every case file is a copy of one mixed three-zone topology containing twelve devices, including an unrelated off-canvas power-distribution device present in every file and an unconnected switch floating on the canvas, so a per-case file still shows the other cases' hosts. The Enterprise topology was previously downgraded to a home-router guest SSID plus a RADIUS server because an automation tool could not drive the wireless LAN controller's web GUI; whether the real controller stack works in Packet Tracer was never tested. The student therefore needs a rebuild in which each of the six verification cases is performed completely on camera, starting from a blank canvas, and the file saved at the end of that performance is the deliverable for that case.

## Solution

Rebuild the report on one feature branch with six independent case chapters assembled into a single final film. Each chapter starts from a blank Packet Tracer canvas on camera, performs the complete operation (add devices, connect them, configure wireless security and addressing, associate a client, and test with ping), and ends by saving the resulting clean Packet Tracer file on camera. The six chapters cover Open Wi-Fi success, WPA2-Personal with the correct password, WPA2-Personal with a wrong password, WPA2-Enterprise as alice, WPA2-Enterprise as bob, and WPA2-Enterprise with a wrong password. Enterprise chapters use the full, non-downgraded controller stack. A short introduction, brief concept-animation bridges, and a closing recap answer the assignment's four required questions, with cloned-voice narration approved by the student before synthesis. The slides and PDF are updated in the same branch so their claims, topology imagery, and case matrix match the new chapters and clean files.

## User Stories

1. As a student, I want each case chapter to begin from a blank canvas on camera, so that viewers can see the topology did not exist before the chapter started.
2. As a student, I want to watch devices being added on camera, so that the chapter shows a complete build rather than a pre-built topology being opened.
3. As a student, I want to watch cabling being connected on camera, so that every wired path in the final file is explained by visible action.
4. As a student, I want to watch wireless security being configured on camera, so that SSID, security mode, and passwords are demonstrably set rather than merely claimed.
5. As a student, I want to watch the client associate and receive an address on camera, so that success is observable rather than narrated.
6. As a student, I want to watch a real ping execution for every case, so that success and failure are both evidenced by traffic results.
7. As a student, I want each chapter to end by saving its file on camera, so that the delivered clean file is provably the product of that chapter's operations.
8. As a student, I want six separate clean files instead of one mixed master file, so that opening a case file shows only that case's hosts.
9. As a student, I want no unrelated or off-canvas devices in any clean file, so that a teacher opening a file sees only the topic-relevant topology.
10. As a student, I want the Open case to stand alone without borrowing another zone's router, so that its DHCP and gateway behaviour are self-contained and understandable.
11. As a student, I want the wrong-password Personal case rebuilt completely from blank, so that it does not depend on footage captured for the correct-password case.
12. As a student, I want the bob case rebuilt completely from blank, so that the second account is demonstrated independently rather than implied.
13. As a student, I want the Enterprise cases to use a real wireless LAN controller with a registered light-weight access point, so that the topology matches the assignment's Enterprise requirement without downgrade.
14. As a student, I want to watch the RADIUS server user accounts being created, so that per-user authentication is shown as a deliberate configuration step.
15. As a student, I want to watch the controller trusting the RADIUS server, so that the shared-secret relationship is distinguished from user passwords on camera.
16. As a student, I want alice and bob each to succeed with their own account, so that independent per-user credentials are demonstrated.
17. As a student, I want the wrong Enterprise password to be rejected visibly, so that Access-Reject behaviour is evidenced by a failed association and failed ping.
18. As a student, I want the four required questions answered explicitly in the film, so that the assignment's mandatory questions are each addressed in words.
19. As a student, I want each chapter's conclusion to state which required question its result informs, so that the film's argument structure is easy to follow.
20. As a student, I want brief concept animation retained between chapters, so that abstract authentication-to-encryption relationships remain visually explained without replacing real operation footage.
21. As a student, I want a closing recap that revisits all four answers, so that the film ends by tying the six cases back to the four questions.
22. As a student, I want my cloned voice used for narration, so that the film keeps the previously approved voice identity.
23. As a student, I want to approve the narration script before synthesis, so that wording and pronunciation fixes are applied before recording audio.
24. As a student, I want waiting time trimmed or accelerated without removing clicks, so that the film is complete but contains no long dead air.
25. As a student, I want step captions burned in plus an external subtitle file, so that the film is watchable muted and accessible afterward.
26. As a teacher/verifier, I want to reopen any clean file and verify SSID, security mode, addressing, RADIUS client and accounts, and case outcome without rebuilding the configuration, so that the film's claims are independently checkable.
27. As a teacher/verifier, I want the slides' case matrix to match the clean files and film chapters, so that all three deliverables tell the same story.
28. As a teacher/verifier, I want the Enterprise slide to describe the real controller installation rather than a downgrade justification, so that the report's claims match its evidence.
29. As a student, I want an exact addressing table approved before recording begins, so that chapters are not recorded against guessed network numbers.
30. As a student, I want feasibility spikes for GUI device dragging and for the controller stack to pass before chapter recording is designed around them, so that recording does not start on unproven assumptions.
31. As a student, I want a defined escalation path if the controller spike fails, so that failure triggers more attempts or a joint re-decision instead of a silent downgrade.
32. As a student, I want all planning and changes for this rebuild contained in one feature branch and one planning folder, so that the work has a single reviewable home.
33. As a student, I want previous deliverables preserved alongside new ones until final acceptance, so that the rebuild never destroys the last known-good submission.
34. As a student, I want a verification report plus my own viewing and listening pass before the work is declared complete, so that acceptance rests on my inspection rather than on the producer's claim.

## Implementation Decisions

- One feature branch contains all planning and all changes for this rebuild; planning documents live in a single feature planning folder, and there is exactly one current spec for the feature.
- The film is structured as a short introduction (assignment topic and the four required questions), six independent complete-operation case chapters, brief concept-animation bridges, and a closing recap answering the four questions.
- A case chapter is defined by its boundaries: it starts with Packet Tracer opened to a blank canvas on camera and ends with saving that case's clean file on camera. If a new blank workspace contains any default device, removing it is performed on camera inside the chapter.
- Nothing is built off camera. Device creation, cabling, renaming, and configuration all occur while recording is running; the operator performs real pointer and keyboard actions in the GUI. Only if a dedicated spike proves GUI dragging is rejected by Packet Tracer may device creation fall back to script-engine commands executed on camera, with an on-screen caption disclosing the method.
- The operator is the agent driving the desktop; the student reviews drafts and performs final acceptance only.
- Each of the six cases is built completely from blank. The wrong-password Personal case and the bob case are full rebuilds, not continuations of a previous chapter's topology.
- There is no single three-zone master file. Deliverables are six per-case clean files, each containing only that case's devices and links, with no unrelated, unconnected, or off-canvas devices.
- Canonical demo values are retained from the previous report: SSIDs HOME-WIFI-1151, OPEN-WIFI-1151, and ENT-WIFI-1151; Personal passphrase homepass1151; Enterprise accounts alice and bob with their existing demo passwords; wrong-password attempts use wrongpass1151; the controller-to-RADIUS shared secret is radius1151. All values remain lab-demo credentials.
- Addressing follows the original full design intent: Home uses 192.168.10.0/24, Open uses 192.168.20.0/24, and Enterprise uses management 192.168.100.0/24, wireless-user VLAN 30 at 192.168.30.0/24, and RADIUS at 172.31.1.254/24. The exact per-device address and DHCP-pool table is produced after the spikes and approved by the student before any chapter is recorded.
- Open case device scope: one access point, one wireless laptop, and one server that also provides DHCP for the case LAN; the access point connects directly to the server.
- Personal case device scope: one home wireless router providing DHCP, one wireless laptop, and one wired server on the router LAN.
- Enterprise case device scope, without downgrade: one WLC 2504, one LAP 3702i registered to it, one Catalyst 3560 switch, one Server-PT acting as RADIUS AAA server, and one wireless laptop; per spike 02 / D-ENT-1 option A (approved 2026-12-20), the WLC has a VLAN30 dynamic interface with an enabled internal DHCP pool, while the runtime VLAN30 lease is served by the Catalyst 3560 `ip dhcp pool VLAN30` (192.168.30.10–20) over the local-switching trunk (Fa0/3, native VLAN100, allowed 30,100).
- Two feasibility spikes gate chapter design. The dragging spike passes only when a device is added by GUI drag, renamed, and cabled entirely in the GUI on a blank canvas. The controller spike passes only when all of the following hold: the controller management interface is configurable, the light-weight AP registers, the Enterprise WLAN using WPA2 with 802.1X exists, the RADIUS server accepts the alice account, and the laptop obtains a VLAN-30 address (on the approved switch VLAN-30 DHCP path when WLC local switching is used) and pings successfully. Spike recordings are validation artifacts and are not used in the final film.
- Controller-spike escalation order is fixed: repeated manual GUI attempts, then the older Packet Tracer release as an alternative environment, then student-operated GUI with agent recording, and only then a joint re-decision with the student. A silent downgrade to a home-router guest SSID is prohibited at every failure point.
- Chapter evidence hierarchy: the primary evidence shown on camera is the client's Link Information association state, its obtained address, and the ping result (replies for success cases, timeouts for failure cases). Simulation-mode capture of Access-Accept or Access-Reject packet events is attempted as supporting evidence in the alice and wrong-password Enterprise chapters; if Packet Tracer's retry behaviour freezes the GUI first, the primary evidence stands and the limitation is captioned.
- Narration is recorded after silent operation capture, using the student's previously approved cloned voice and unchanged synthesis recipe (sample integrity verified by checksum before use, pronunciation transforms, pause shaping, loudness normalization). The student approves the full narration script before synthesis. Operation waits are trimmed or accelerated, while clicks and typed entries remain at real-time speed.
- Recording captures the entire 1920x1080 X11 screen (full-screen x11grab, not a cropped Packet Tracer window); the finished film keeps the established output shape (1080p video, burned-in captions plus an external subtitle file).
- Slides and PDF are updated in the same branch, preserving the existing deck structure and changing only affected content: the master-file narrative, topology imagery, the six-case matrix mapped to the new chapters, and the former downgrade explanation replaced by the real controller installation description.
- Previous deliverables remain in the working tree under their existing names until final acceptance; new clean files and the new film use new names. Removal of superseded artifacts is decided only at acceptance.

## Testing Decisions

- A good test here is externally observable behaviour, not implementation detail: a client visibly associates (or visibly fails to associate), obtains an address in the expected network (or falls back to a link-local address), and pings the expected target with replies or timeouts. Configuration claims are tested by reopening the saved clean file and inspecting the same values the film showed being set.
- The highest testing seam is the finished chapter itself: the recorded performance plus the file saved at its end are tested together, so the recording must be able to explain the saved topology and the saved topology must reproduce the recorded outcome when reopened.
- The addressing-table approval is a pre-recording test gate: no chapter is recorded until its network numbers, gateway, DHCP source, and ping target are written down and approved.
- A secondary, read-only verification seam queries the live topology through the existing scripting bridge to confirm association state, SSID, and address after boot. This follows the prior cases' verification approach, in which the bridge check was secondary evidence behind the on-screen Link Information and ping result; the same hierarchy is retained.
- Prior art from the previous build is reused where it already proved itself at these seams: X11 full-screen recording (now entire 1920x1080 screen) of the Packet Tracer session, GUI Link Information and Command Prompt ping walkthroughs, post-boot association/address checks, ping frame inspection (four replies versus four timeouts), subtitle and media probing of the finished film, and slide-to-configuration cross-checks.
- Spike outcomes are tested at the same seams before they are believed: dragging is tested by an actual on-camera drag, rename, and cable on a blank canvas; the controller stack is tested by an actual registration, authentication, address assignment, and ping, not by configuration screenshots alone.
- Final acceptance is a joint seam: a verification report enumerates, per case, the reopened-file configuration check and the chapter's association/address/ping evidence, and the student then watches the complete film and listens to the narration before completion is declared.

## Out of Scope

- Implementing WPA3, WPS, fast roaming, MAC filtering, or radio-frequency planning; WPA3 may be mentioned only as a recommendation.
- Using any real credentials, real certificates, or a production RADIUS deployment; every password and shared secret remains a labelled lab demo value.
- Changing the assignment's topic, its five suggested experiments, or its four required questions.
- Preserving a single mixed three-zone master topology file as a deliverable.
- Any Enterprise arrangement that substitutes a home-router guest network for the wireless LAN controller stack.
- Rejected voice approaches from the previous build (alternative synthesizers, instruct-mode cloning, breath-removal processing, pitch manipulation) remain rejected; only the approved zero-shot recipe is used.
- Deleting superseded baseline artifacts before the student accepts the rebuilt deliverables.
- Committing only part of the rebuild outside the single feature branch.

## Further Notes

- The assignment context is unchanged: "Wi-Fi 安全性如何運作？" for the 1151 Computer Network Engineering course, covering Open Wi-Fi, WPA2-Personal, WPA2-Enterprise, 802.1X, and RADIUS, ending in explicit answers to the four required questions about Open versus Personal, Personal versus Enterprise, the purpose of a RADIUS server, and the relationship between authentication and traffic encryption.
- This spec supersedes the previous build's downgrade conclusions. The earlier record shows only that the previously chosen automation tool could not configure the controller GUI; manual GUI configuration and access-point registration were never tested, which is why the controller spike is a gate rather than an assumption.
- The student's cloned-voice sample and synthesis environment from the approved previous film were verified present on this machine during planning, so narration reuse does not depend on replacement audio unless that verification later fails.
- Every Packet Tracer save inherently contains an off-canvas power-distribution template device inserted by the application itself; a clean file is therefore judged by its user-placed Logical-workspace devices (ticket-01 spike finding, reflected in the glossary).
- The scripting-bridge verification seam remains secondary; its GUI module start proved fragile in the spike (unrelated modal launched), so saved-file decoding is the primary automated check where the bridge is unavailable.
- Exact port-level wiring for the controller stack, the final DHCP pool boundaries, and the Simulation capture behaviour under Packet Tracer's wrong-password retry freeze are deliberately deferred to the spike results and the approved addressing table rather than fixed in this spec.
- Repository layout rule for this feature: exactly one planning folder holds the current spec and its work items; superseded planning history remains reachable through version history on the baseline, not through a second parallel planning folder.
