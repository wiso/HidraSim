//**************************************************
// \file DREMTubesRunAction.cc 
// \brief: Implementation of DREMTubesRunAction class 
// \author: Lorenzo Pezzotti (CERN EP-SFT-sim) @lopezzot
// \start date: 7 July 2021
//**************************************************

//Includers from project files
//
#include "DREMTubesRunAction.hh"
#include "DREMTubesEventAction.hh"

//Includers from Geant4
//
//#include "g4root.hh"
#include "G4AnalysisManager.hh"
#include "G4Run.hh"
#include "G4RunManager.hh"
#include "G4UnitsTable.hh"
#include "G4SystemOfUnits.hh"

//Includers from C++
//
#include <string>

//Define constructor
//
DREMTubesRunAction::DREMTubesRunAction( DREMTubesEventAction* eventAction )
    : G4UserRunAction(),
      fEventAction( eventAction ){ 
  
    //print event number per each event (default, can be overwritten with macro)
    //
    G4RunManager::GetRunManager()->SetPrintProgress(1);     

    //Instantiate analysis manager
    //
    auto analysisManager = G4AnalysisManager::Instance();
    analysisManager->SetVerboseLevel( 1 );
    analysisManager->SetNtupleMerging( 1 );

    //Using ROOT as analysisManager type, print it
    //
    G4cout << "DREMTubes-> Using " << analysisManager->GetType() << G4endl;

    //Define ntuple structure
    //
    analysisManager->CreateNtuple("DREMTubesout", "DREMTubesoutput");
    analysisManager->CreateNtupleDColumn("EnergyScin");                     //0
    analysisManager->CreateNtupleDColumn("EnergyCher");                     //1
    analysisManager->CreateNtupleDColumn("NofPMTCherDet");                  //2
    analysisManager->CreateNtupleDColumn("NofPMTScinDet");                  //3
    analysisManager->CreateNtupleDColumn("EnergyDepCalo");                  //4
    analysisManager->CreateNtupleDColumn("PrimaryParticleEnergy");          //5
    analysisManager->CreateNtupleIColumn("PrimaryPDGID");                   //6
    analysisManager->CreateNtupleDColumn("EscapedEnergyl");                 //7
    analysisManager->CreateNtupleDColumn("EscapedEnergyd");                 //8
    analysisManager->CreateNtupleDColumn("PSEnergy");                       //9
    analysisManager->CreateNtupleDColumn("PrimaryX");                       //10
    analysisManager->CreateNtupleDColumn("PrimaryY");                       //11
    analysisManager->CreateNtupleDColumn("NofSiPMScinDet");                 //12
    analysisManager->CreateNtupleDColumn("NofSiPMCherDet");                 //13    
    analysisManager->CreateNtupleDColumn("VertexX");                        //14 primary vertex, world (mm)
    analysisManager->CreateNtupleDColumn("VertexY");                        //15
    analysisManager->CreateNtupleDColumn("ImpactX");                        //16 primary impact on front face, calo frame (mm)
    analysisManager->CreateNtupleDColumn("ImpactY");                        //17
    analysisManager->CreateNtupleDColumn("BLVetoE");                        //18 edep in beam-line veto slabs BL_Veto* (MeV)
    analysisManager->CreateNtupleDColumn("BLTrigE");                        //19 edep in beam-line trigger scintillators BL_T*_scint (MeV)
    // Truth of the primary at the entry of the tracker planes BL_TR<k>_SiX (world frame, mm; -9999 = not crossed)
    analysisManager->CreateNtupleDColumn("TR1X");                           //20
    analysisManager->CreateNtupleDColumn("TR1Y");                           //21
    analysisManager->CreateNtupleDColumn("TR2X");                           //22
    analysisManager->CreateNtupleDColumn("TR2Y");                           //23
    analysisManager->CreateNtupleDColumn("TR3X");                           //24
    analysisManager->CreateNtupleDColumn("TR3Y");                           //25
    analysisManager->CreateNtupleDColumn("TR3DirX");                        //26 direction cosines of the primary at TR3
    analysisManager->CreateNtupleDColumn("TR3DirY");                        //27
    analysisManager->CreateNtupleIColumn("NChTR3");                         //28 charged tracks entering TR3_SiX
    analysisManager->CreateNtupleDColumn("VectorSignals", fEventAction->GetVectorSignals());
    analysisManager->CreateNtupleDColumn("VectorSignalsCher", fEventAction->GetVectorSignalsCher());
    analysisManager->CreateNtupleDColumn("VecTowerE", fEventAction->GetVecTowerE());
    analysisManager->CreateNtupleDColumn("VecSPMT", fEventAction->GetVecSPMT());
    analysisManager->CreateNtupleDColumn ("VecCPMT", fEventAction->GetVecCPMT());
    analysisManager->CreateNtupleDColumn ("VecLeakCounter", fEventAction->GetVecLeakCounter());
    analysisManager->CreateNtupleDColumn ("VecSliceS", fEventAction->GetVecSliceS());
    analysisManager->CreateNtupleDColumn ("VecSliceC", fEventAction->GetVecSliceC());
    analysisManager->CreateNtupleDColumn ("VecSliceAbs", fEventAction->GetVecSliceAbs());
    // C light trapped in the cladding (non-zero only with /tbgeo/cherAirGap > 0); VectorSignalsCher/VecCPMT = core light
    analysisManager->CreateNtupleDColumn ("VectorSignalsCherClad", fEventAction->GetVectorSignalsCherClad());
    analysisManager->CreateNtupleDColumn ("VectorSignalsCherCoreClad", fEventAction->GetVectorSignalsCherCoreClad());
    analysisManager->CreateNtupleDColumn ("VecCPMTClad", fEventAction->GetVecCPMTClad());
    analysisManager->CreateNtupleDColumn ("VecCPMTCoreClad", fEventAction->GetVecCPMTCoreClad());
    analysisManager->FinishNtuple();
      
}

//Define de-constructor
//
DREMTubesRunAction::~DREMTubesRunAction(){
   
    //Delete only instance of G4AnalysisManager
    //
    //delete G4AnalysisManager::Instance();  

}

//Define BeginOfRunAction() and EndOfRunAction() methods
//
void DREMTubesRunAction::BeginOfRunAction( const G4Run* Run )  { 
    
    //Save random seeds (optional)
    //
    //G4RunManager::GetRunManager()->SetRandomNumberStore( true );
    
    //Open output file, one per Run
    //
    auto analysisManager = G4AnalysisManager::Instance();
    std::string runnumber = std::to_string( Run->GetRunID() );
    G4String outputfile = "DREMTubesout_Run"+runnumber+".root";
    analysisManager->OpenFile( outputfile );

}

void DREMTubesRunAction::EndOfRunAction( const G4Run* ) {
  
    auto analysisManager = G4AnalysisManager::Instance();

    analysisManager->Write();
    analysisManager->CloseFile();

}

//**************************************************
