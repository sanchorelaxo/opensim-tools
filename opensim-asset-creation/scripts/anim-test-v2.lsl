// anim-test-v2.lsl
// Tests llStartAnimation with OpenSim Library animations

integer gAnimPermGranted = FALSE;

default
{
    state_entry()
    {
        llOwnerSay("Anim Test v2 - Requesting animation permission...");
        llRequestPermissions(llGetOwner(), PERMISSION_TRIGGER_ANIMATION);
    }
    
    run_time_permissions(integer perm)
    {
        if (perm & PERMISSION_TRIGGER_ANIMATION) {
            gAnimPermGranted = TRUE;
            llOwnerSay("Permission granted! Starting handshake...");
            llStartAnimation("handshake");
            llOwnerSay("Started: handshake");
            llSetTimerEvent(4.0);
        } else {
            llOwnerSay("Permission denied!");
        }
    }
    
    timer()
    {
        llStopAnimation("handshake");
        llOwnerSay("Trying tpose...");
        llStartAnimation("tpose");
        llOwnerSay("Started: tpose");
        llSetTimerEvent(4.0);
    }
    
    touch_start(integer total_number)
    {
        if (!gAnimPermGranted) {
            llOwnerSay("Requesting permission...");
            llRequestPermissions(llGetOwner(), PERMISSION_TRIGGER_ANIMATION);
            return;
        }
        
        llOwnerSay("Touched - trying wave");
        llStopAnimation("handshake");
        llStopAnimation("tpose");
        llStartAnimation("wave");
        llOwnerSay("Started: wave");
    }
    
    touch_end(integer num_detached)
    {
        llStopAnimation("wave");
        llOwnerSay("Stopped animation");
    }
    
    on_rez(integer param)
    {
        llResetScript();
    }
}