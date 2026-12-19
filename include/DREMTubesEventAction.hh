//**************************************************
// \file DREMTubesEventAction.hh
// \brief: Definition of DREMTubesEventAction class
// \author: Lorenzo Pezzotti (CERN EP-SFT-sim) @lopezzot
// \start date: 7 July 2021
//**************************************************

//Prevent including header multiple times
//
#ifndef DREMTubesEventAction_h
#define DREMTubesEventAction_h 1

//Includers from Geant4
//
#include "G4UserEventAction.hh"
#include "globals.hh"

//Includers from C++
//
#include <vector>

class DREMTubesEventAction : public G4UserEventAction {
    
    public:
        //Constructor
        //
        DREMTubesEventAction();
        //De-constructor
        //
        virtual ~DREMTubesEventAction();

        virtual void  BeginOfEventAction(const G4Event* event);
        virtual void    EndOfEventAction(const G4Event* event);
    
        void AddScin(G4double de);//Add energy in scintillating fibers
        void AddCher(G4double de);//Add energy in Cherenkov fibers
        void Addenergy(G4double de);//Add energy depositedin calo
        void SavePrimaryPDGID(G4int pdgid);
        void SavePrimaryXY(G4double x, G4double y);
        void SaveAbsorberMaterial(G4String AbsorberMaterialName);
        void SavePrimaryEnergy(G4double primaryparticleenergy);
        //void AddEscapedEnergy(G4double escapedenergy);
        void AddEscapedEnergyl(G4double escapedenergy);
        void AddEscapedEnergyd(G4double escapedenergy);       
        void AddPSEnergy(G4double de);
        void AddBLVetoE(G4double de) { BLVetoE += de; }
        void AddBLTrigE(G4double de) { BLTrigE += de; }
        //Truth at the beam-line tracker planes (entry of BL_TR<k>_SiX, world frame, mm):
        //primary e+ position at TR1..TR3, direction at TR3, number of charged tracks entering TR3_SiX
        void SetTrackerHit(G4int k, G4double x, G4double y, G4double dx, G4double dy) {
            if (k < 1 || k > 3 || TRX[k-1] > -9000.) return;
            TRX[k-1] = x; TRY[k-1] = y;
            if (k == 3) { TR3DirX = dx; TR3DirY = dy; }
        }
        void AddChargedTR3() { NChTR3 += 1; }

        //Save vectors in ntuple
	//
        std::vector<G4double>& GetVectorSignals() {return VectorSignals;} 
        std::vector<G4double>& GetVectorSignalsCher() {return VectorSignalsCher;}
	std::vector<G4double>& GetVecTowerE() {return VecTowerE;}
	std::vector<G4double>& GetVecSPMT() {return VecSPMT;}
	std::vector<G4double>& GetVecCPMT() {return VecCPMT;}
        //Cherenkov light trapped in the cladding (only with /tbgeo/cherAirGap > 0)
        std::vector<G4double>& GetVectorSignalsCherClad() {return VectorSignalsCherClad;}
        std::vector<G4double>& GetVectorSignalsCherCoreClad() {return VectorSignalsCherCoreClad;}
        std::vector<G4double>& GetVecCPMTClad() {return VecCPMTClad;}
        std::vector<G4double>& GetVecCPMTCoreClad() {return VecCPMTCoreClad;}
    std::vector<G4double>& GetVecLeakCounter() {return VecLeakCounter;}
        // Longitudinal-profile study (study/sampling-long): energy per depth slice
        std::vector<G4double>& GetVecSliceS() {return VecSliceS;}
        std::vector<G4double>& GetVecSliceC() {return VecSliceC;}
        std::vector<G4double>& GetVecSliceAbs() {return VecSliceAbs;}
        void AddSlice(G4int kind, G4int slice, G4double de); // kind 0=S fibre, 1=C fibre, 2=rest of calorimeter
        static G4int SliceIndex(G4double depth); // depth from module front face [mm]
        static const G4int NofSlices = 92;       // 0: depth<0, 1..50: 10 mm (0-500), 51..90: 50 mm (500-2500), 91: depth>=2500 or outside calo

        //Fill vector of scintillating fibers with energy deposition
        //
        void AddVectorScin(G4double de, G4int fiber); 
        //Fill vector of cherenkov fibers with chernekov photoelectrons
        //
        void AddVectorCher(G4int fiber, G4int n, G4int lightClass = 0);
        //Fill vector of energy in each tower
	//
	void AddVecTowerE(G4int TowerID, G4double de);
        //Fill vector of signals in scintillating PMTs
	//
    	void AddVecSPMT(G4int PMTID, G4double de);
    	//Fill vector of signals in Cherenkov PMTs
        //
	void AddVecCPMT(G4int PMTID, G4double de, G4int lightClass = 0);
    //
    //  Fill leakage counter with deposited energy
    void AddVecLeakCounter(G4int LCID, G4double de);
    //    

    private:
        G4double  EnergyScin; //Energy in scintillating fibers
        G4double  EnergyCher; //Energy in Cherenkov fibers
        G4int     NofCherDet; //Number of Cherenkov p.e. detected 
    	G4int     NofScinDet; //Number of Scintillating p.e. detected
        G4double  EnergyDepCalo;  //Energy deposited in the calorimeter (tubes + air of its structure; no invisible energy)
        G4int     PrimaryPDGID; //PDGID of primary particle
        G4double  PrimaryParticleEnergy; //Primary particle energy
        G4double  PrimaryX; //Primary particle energy
        G4double  PrimaryY; //Primary particle energy
        //G4double  EscapedEnergy; //Energy deposited in leakage absorber
        G4double  EscapedEnergyl; //Energy deposited in leakage lateral absorber
        G4double  EscapedEnergyd; //Energy deposited in leakage longitudinal absorber        
	G4double  PSEnergy;
	G4double  BLVetoE, BLTrigE;
	G4double  TRX[3]{-9999.,-9999.,-9999.}, TRY[3]{-9999.,-9999.,-9999.}, TR3DirX{-9999.}, TR3DirY{-9999.};
	G4int     NChTR3{0};
        // Primary vertex (world frame, gun plane) and straight-line impact point of the
        // primary on the calorimeter front face, in the calorimeter frame (mm)
        G4double  VertexX;
        G4double  VertexY;
        G4double  ImpactX;
        G4double  ImpactY;
        void ComputeImpact(const G4Event* event);

        //Vector of SiPMs filled with scintillating signals
    	//
        std::vector<G4double> VectorSignals;
        //Vector of SiPMs filled with Cherenkov signals
	//
        std::vector<G4double> VectorSignalsCher;
	//Vector of PMTs filled with scintillating signals
    	//
    	std::vector<G4double> VecSPMT;
    	//Vector of PMTs filled with Cherenkov signals
    	//
	std::vector<G4double> VecCPMT;
        std::vector<G4double> VectorSignalsCherClad, VectorSignalsCherCoreClad, VecCPMTClad, VecCPMTCoreClad;
    	//Vector of energy deposited in towers
	//
    	std::vector<G4double> VecTowerE;
        //
   	    std::vector<G4double> VecLeakCounter;
        std::vector<G4double> VecSliceS;
        std::vector<G4double> VecSliceC;
        std::vector<G4double> VecSliceAbs;
        //        

};

//Inline functions definition
//
//inline void DREMTubesEventAction::AddEscapedEnergy(G4double escapedenergy){
//    EscapedEnergy += escapedenergy;
//}
inline void DREMTubesEventAction::AddEscapedEnergyl(G4double escapedenergy){
    EscapedEnergyl += escapedenergy;
}
inline void DREMTubesEventAction::AddEscapedEnergyd(G4double escapedenergy){
    EscapedEnergyd += escapedenergy;
}
inline void DREMTubesEventAction::SavePrimaryPDGID(G4int pdgid){
    PrimaryPDGID = pdgid;
}
inline void DREMTubesEventAction::SavePrimaryXY(G4double x, G4double y){
    PrimaryX = x;
    PrimaryY = y;
}


inline void DREMTubesEventAction::SavePrimaryEnergy(G4double primaryparticleenergy){
    PrimaryParticleEnergy = primaryparticleenergy;
}

inline void DREMTubesEventAction::AddVectorScin(G4double de, G4int fiber) {
    VectorSignals.at(fiber) += de;
}

inline void DREMTubesEventAction::AddVectorCher(G4int fiber, G4int n, G4int lightClass) {
    auto& v = (lightClass == 1) ? VectorSignalsCherClad : (lightClass == 2) ? VectorSignalsCherCoreClad : VectorSignalsCher;
    v.at(fiber) = v.at(fiber) + n;
}

inline void DREMTubesEventAction::AddVecTowerE(G4int TowerID, G4double de) {
    VecTowerE.at(TowerID) += de;
}

inline void DREMTubesEventAction::AddVecSPMT(G4int PMTID, G4double de) {
    VecSPMT.at(PMTID) += de;
}

inline void DREMTubesEventAction::AddVecCPMT(G4int PMTID, G4double de, G4int lightClass) {
    auto& v = (lightClass == 1) ? VecCPMTClad : (lightClass == 2) ? VecCPMTCoreClad : VecCPMT;
    v.at(PMTID) += de;
}

inline G4int DREMTubesEventAction::SliceIndex(G4double depth) {
    if (depth < 0.) return 0;
    if (depth < 500.) return 1 + G4int(depth/10.);
    if (depth < 2500.) return 51 + G4int((depth-500.)/50.);
    return NofSlices-1;
}

inline void DREMTubesEventAction::AddSlice(G4int kind, G4int slice, G4double de) {
    if (kind == 0) VecSliceS.at(slice) += de;
    else if (kind == 1) VecSliceC.at(slice) += de;
    else VecSliceAbs.at(slice) += de;
}

inline void DREMTubesEventAction::AddVecLeakCounter(G4int LCID, G4double de) {
    VecLeakCounter.at(LCID) += de;
}

inline void DREMTubesEventAction::AddScin(G4double de){
    EnergyScin += de;
}

inline void DREMTubesEventAction::AddCher(G4double de){
    EnergyCher += de;
}

inline void DREMTubesEventAction::Addenergy(G4double de){
    EnergyDepCalo += de;
}

inline void DREMTubesEventAction::AddPSEnergy(G4double de){
    PSEnergy += de;
}
#endif

//**************************************************
