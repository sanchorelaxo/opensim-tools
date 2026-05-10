// Test animation from OpenSim Library
// This script attempts to start library animations using llStartAnimation

default
{
    state_entry()
    {
        llOwnerSay("Testing OpenSim Library animations...");
        
        // List of library animations to try
        // These should be available in OpenSim Library
        
        // First, try to start 'handshake' - common library animation
        llStartAnimation("handshake");
        llOwnerSay("Started: handshake");
        
        // Stop after 3 seconds and try next
        llSetTimerEvent(3.0);
    }
    
    timer()
    {
        llSetTimerEvent(0.0);
        
        // Stop current animation
        llStopAnimation("handshake");
        
        // Try tpose
        llSleep(0.5);
        llStartAnimation("tpose");
        llOwnerSay("Started: tpose");
        
        llSetTimerEvent(3.0);
        
        // We'll cycle through animations
        // If this works, the library animations are accessible
    }
    
    touch_start(integer total_number)
    {
        llOwnerSay("Touched - cycling animations");
        
        // Cycle through common library animations
        list animations = ["handshake", "tpose", "tpose2", "wave", "dance1"];
        integer i = llList2Integer(animations, 0);
        
        llStopAnimation("handshake");
        llStopAnimation("tpose");
        llStopAnimation("tpose2");
        llStopAnimation("wave");
        llStopAnimation("dance1");
        
        llStartAnimation("handshake");
        llOwnerSay("Playing: handshake");
    }
    
    touch_end(integer num_detached)
    {
        llStopAnimation("handshake");
        llOwnerSay("Stopped animation");
    }
}