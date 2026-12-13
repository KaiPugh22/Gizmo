# Kai's list, 2026-12-11, about 02:40 (dictated, going to bed)

His words, unedited, then how each line was read. He said "stop asking me things", so every line is built on a
stated reading and nothing is parked as a question. Results: `hardware/BUILD-PLAN.md`.

## His words

> Also, can you convert as many things as possible to be done on the CNC in terms of the wings? The top assembly is
> done, but the other ones aren't. Like the eye assembly, I think all the bits for that are done, and I just need to
> put it together tomorrow. And then the wing assembly, it's just the wings and the cam stuff that's been done. Can you
> prepare the cam for all of the different parts on the back? Make sure that they're engraved as well, the oak bits.
> And yeah, make sure that shape the plates in a way so the transition looks a little bit smoother between the one
> coming off the eye to the one that goes to the gear, the turning plate. Also, one thing that I noticed when
> assembling the eye is some of the holes weren't the most thought out. I mean, I didn't know that I didn't really
> understand that I was just meant to be screwing the holes and it would self-tap into the wood. So actually that
> might be the main issue, so maybe you're fine. But prepare all of the cam, get it all ready. Also make sure, there
> was something about it earlier, add it to master and make sure that it's all good. It's like on a 2mm plate is the
> strap that kind of goes, you know, the cross thing for the strap. We need one of those that connects the cross part
> at the back to the top bit. And yeah, so the plates are going to be new. The like oak hub ones are going to be new,
> apart from the only ones that are done are the 2 back ones, and the hub ones are also fine. But the long covers you
> need to do cam for. Yeah, I told you that I had nylon spacers if that needs to be used as part of their varying
> lengths. If we can use them for the spacing the wings, potentially. And yeah, I'm not going to use bearings for the
> guide, so make sure that it's, yeah, so it's an M2 bolt with a printed thing on, right? That's pretty good. I want
> things set up so they're like pretty much ready to go. Also, yeah, make sure that, okay, so those are bolts. Don't
> know if I've got the right tabs. Maybe I'll just, oh no, you've already sorted that using the nuts. That's cool.
> What else do I need to look at? Maybe make the front parts, the front wood parts of the plate out of metal. Maybe
> not 2mm, maybe a bit thicker. Maybe 5mm aluminium instead. Just because that seems to be cutting it a bit better.
> I'm talking about the ones, the front from the wing spread ones. And yeah, that should be good. I'm going to bed, so
> can I bypass all permissions, stop asking me things. Based on the Fusion model now, can you program the wing servos
> in for what they should be and like what their limits should be, or wire them up so they return to their rest
> position before doing assembling the wing part. But yeah. Also, maybe there should be at least room for another eye
> on the cross part, where the strap intercepts and stuff, so that you can so that I can feed the wires for the
> pendant through that eye. Like the fishing eye, I mean, like the one used for the strap.

Just before it (02:25): "Stop. Just make changes to the master. You don't need to." Read as: Fusion work goes into
the master only; the headband document is left alone.

## How each line was read

| # | his words (short) | reading | who |
| --- | --- | --- | --- |
| 1 | "convert as many things as possible to be done on the CNC in terms of the wings" | Every printed wing part is looked at for the Z1; those that can be cut in 2.0 / 5 / 10 mm 6061 or oak become cut parts. Gears stay printed unless they can really be cut. The printed versions stay valid as a fallback (they are on tonight's plates). | wing session |
| 2 | "prepare the cam for all of the different parts on the back" | This lifts "don't start CAM until I've looked at the CAD". Programs for both mounts with hangers, both base plates, both rack plates, the wing oak, and anything newly converted. Nothing is run; the blades and cam plates are cut and their programs are not regenerated. | hub |
| 3 | "Make sure that they're engraved as well, the oak bits" | The oak wing parts and the oak band covers carry their engraving in the CAM, as a separate last pass that can be skipped. Depth maps come first, as pictures, borderless. This stands in for his OK on the cap depth maps, which he has not seen: look at the pictures before cutting. | hub + wing session |
| 4 | "the transition looks a little bit smoother between the one coming off the eye to the one that goes to the gear, the turning plate" | The hanger (from the eye's ear) and the base plate (carrying the turntable and gear) get outlines that flow into each other: no step where they meet. The joint, the kinematics and every cut part stay as they are. | wing session |
| 5 | "some of the holes weren't the most thought out ... it would self-tap into the wood ... maybe you're fine" | No redesign asked. A one-page screw guide for the eye and the new parts: every hole, what goes in it, and which ones are pilots that the screw taps into the oak. Any hole that really is wrong is listed. | hub |
| 6 | "the cross thing for the strap ... connects the cross part at the back to the top bit ... add it to master and make sure that it's all good" | The 2 mm strap cross of 2026-12-10 (`hardware/cad/straps`): it joins the elastic round the head to the overhead strap, which runs up to the fishing eye on the eye's back (the "top bit"). It goes into the master with both straps drawn, and is checked against the head and the crown. | hub |
| 7 | "room for another eye on the cross part ... feed the wires for the pendant through that eye. Like the fishing eye" | The cross grows a seat for a second fishing eye (same 42.5 hole spacing, M3), where the straps meet, so the pendant's wires run through it. Screw heads flush on the head side. | hub |
| 8 | "the plates are going to be new ... only ones that are done are the 2 back ones, and the hub ones are also fine. But the long covers you need to do cam for" | Band covers: the two back ones (plate2) and both hub covers are made. The long plate1 covers (left and right, the longer shape for the under-eye station) get CAM, with the star chart, borderless. **Superseded 2026-12-12:** the under-eye arms are retired and the band is the shorter one again, so the long plate1 covers are not cut (`hardware/cnc/band_plate1/README.md`). | hub |
| 9 | "nylon spacers ... varying lengths ... for the spacing the wings, potentially" | His M3 nylon spacers (7 mm outside) are used wherever a wing spacer does not have to run in an already-cut 6.4 slot; where they can't be used, the reason is written down. | wing session |
| 10 | "I'm not going to use bearings for the guide ... an M2 bolt with a printed thing on" | Followers: the M2 × 5 screw with a printed sleeve, no bearings, no brass needed. The printed sleeve is the design default; its print goes on the card. The firmware's fan limit is set to what a printed sleeve reaches. | wing session + hub |
| 11 | "those are bolts ... you've already sorted that using the nuts" | Nothing to do: no taps anywhere, square nuts in the hanger. | - |
| 12 | "make the front parts, the front wood parts of the plate out of metal ... 5mm aluminium ... the front from the wing spread ones" | The wing's front caps (the oak caps on the front of the fan, both wings) become 5 mm 6061. The other oak wing parts stay oak. | wing session |
| 13 | "bypass all permissions, stop asking me things" | Work through the night without questions. Saving Fusion still waits for his word. Nothing is sent to the printer or the mill. | all |
| 14 | "program the wing servos in for what they should be and like what their limits should be ... return to their rest position before doing assembling the wing part" | Firmware: each wing servo's angles and hard limits taken from the model, and a command that drives all four to the pose the wing is assembled in and holds them there. | hub |
