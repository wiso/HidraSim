//**************************************************
// \file DREMTubesTrackingAction.hh
// \brief: Definition of DREMTubesTrackingAction class.
//         Tags the tracks that belong to the electromagnetic
//         component of the shower.
//**************************************************

//Prevent including header multiple times
//
#ifndef DREMTubesTrackingAction_h
#define DREMTubesTrackingAction_h 1

//Includers from Geant4
//
#include "G4UserTrackingAction.hh"
#include "globals.hh"

//Includers from C++
//
#include <vector>

class G4Track;
class DREMTubesEventAction;

// A track belongs to the EM component if
//  - it is a primary e-, e+ or gamma, or
//  - it is a gamma, e- or e+ from the decay of a pi0, eta or eta', or
//  - its parent belongs to the EM component.
// Everything else (delta rays of hadrons, nuclear de-excitation gammas,
// electrons from muon decays, ...) belongs to the non-EM component.
//
class DREMTubesTrackingAction : public G4UserTrackingAction {

    public:
        DREMTubesTrackingAction(DREMTubesEventAction* eventAction);
        virtual ~DREMTubesTrackingAction();

        virtual void PreUserTrackingAction(const G4Track* track);

        //True if the track being tracked belongs to the EM component
        //
        G4bool IsEM() const { return fIsEM; }

    private:
        DREMTubesEventAction* fEventAction;
        G4bool fIsEM = false;

        //Flags indexed by track ID, reset at the first track of each event.
        //Geant4 always tracks a parent before its secondaries.
        //
        std::vector<bool> fEMTracks;     //track in the EM component
        std::vector<bool> fMesonTracks;  //pi0, eta or eta' track

};

#endif

//**************************************************
