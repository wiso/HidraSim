//**************************************************
// \file DREMTubesTrackingAction.cc
// \brief: Implementation of DREMTubesTrackingAction class
//**************************************************

//Includers from project files
//
#include "DREMTubesTrackingAction.hh"
#include "DREMTubesEventAction.hh"

//Includers from Geant4
//
#include "G4OpticalPhoton.hh"
#include "G4Track.hh"

//Includers from C++
//
#include <cstdlib>

namespace {
    G4bool Test(const std::vector<bool>& flags, G4int id) {
        return id >= 0 && static_cast<std::size_t>(id) < flags.size() && flags[id];
    }
    void Set(std::vector<bool>& flags, G4int id) {
        if (static_cast<std::size_t>(id) >= flags.size()) flags.resize(id + 1, false);
        flags[id] = true;
    }
}

//Define constructor
//
DREMTubesTrackingAction::DREMTubesTrackingAction( DREMTubesEventAction* eventAction )
    : G4UserTrackingAction(),
    fEventAction( eventAction ) {}

//Define de-constructor
//
DREMTubesTrackingAction::~DREMTubesTrackingAction() {}

//Define PreUserTrackingAction() method
//
void DREMTubesTrackingAction::PreUserTrackingAction( const G4Track* track ) {

    const G4int id = track->GetTrackID();
    const G4int parent = track->GetParentID();

    //Clear the flags of the previous event. If there are several primaries
    //they are not tracked in order, so do it on event change, not on ID 1.
    //
    if ( fEventAction->TakeNewEventFlag() ) {
        fEMTracks.clear();
        fMesonTracks.clear();
    }

    //A track suspended by a process that tracks its secondaries first
    //(scintillation, see DREMTubesOpticalPhysics) passes here again when
    //it resumes: keep its tag and do not count it twice in EnergyEMProduced
    //
    if ( Test( fEMTracks, id ) ) {
        fIsEM = true;
        return;
    }

    fIsEM = Test( fEMTracks, parent );

    //Optical photons inherit the tag of the parent and have no secondaries
    //
    if ( track->GetParticleDefinition() == G4OpticalPhoton::Definition() ) return;

    const G4int pdg = std::abs( track->GetParticleDefinition()->GetPDGEncoding() );

    if ( !fIsEM && ( pdg == 11 || pdg == 22 ) &&
         ( parent == 0 || Test( fMesonTracks, parent ) ) ) {
        //This track starts an EM shower
        //
        fIsEM = true;
        fEventAction->AddEMProduced( track->GetKineticEnergy() );
    }

    if ( fIsEM ) Set( fEMTracks, id );
    else if ( pdg == 111 || pdg == 221 || pdg == 331 ) Set( fMesonTracks, id );

}

//**************************************************
