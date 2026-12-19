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
#include <atomic>
#include <map>
#include <string>
#include <vector>
#include <array>
class G4ParticleDefinition;

class DREMTubesDetectorConstruction;

class DREMTubesEventAction : public G4UserEventAction {

    public:
        //Constructor
        //
        explicit DREMTubesEventAction(const DREMTubesDetectorConstruction& detector);
        void SetSavePrimaryDirection(G4bool value) { fSavePrimaryDirection = value; }
        //First seed of the master random engine for the current run (set by the
        //master run action, read by all worker threads); saved as "RandomSeed"
        static void SetRunSeed(G4long seed) { fRunSeed.store(seed); }
        static G4long GetRunSeed() { return fRunSeed.load(); }
        //De-constructor
        //
        virtual ~DREMTubesEventAction();

        virtual void  BeginOfEventAction(const G4Event* event);
        virtual void    EndOfEventAction(const G4Event* event);

        // Physical deposits for the All*Fibers branches, summed over cores and
        // claddings. Neutral particles contribute, except optical photons.
        // Ionizing is the total deposit minus the non-ionizing deposit.
        void AddScinFiberDeposit(G4double total, G4double ionizing);
        void AddCherFiberDeposit(G4double total, G4double ionizing);
        void Addenergy(G4double de);//Add energy depositedin calo
        void SaveAbsorberMaterial(G4String AbsorberMaterialName);
        //void AddEscapedEnergy(G4double escapedenergy);
        void AddEscapedEnergyl(G4double escapedenergy);
        void AddEscapedEnergyd(G4double escapedenergy);
        void AddBackscatterEnergy(G4double energy);
        void AddPSEnergy(G4double de);
        //Energy balance (truth): one term per way the energy can go,
        //with EnergyDepCalo + PSEnergy + sum(VecLeakCounter) their sum equals the available energy of the primary event by event
        //(PrimaryParticleEnergy + 2 m_e for e+, + m for mesons/muons; see AvailableEnergy)
        enum BalanceTerm { kBalEdepAir, kBalEscNu, kBalEscMu, kBalEscN,
                           kBalEscGamma, kBalEscEM, kBalEscOther, kBalNuclear,
                           kBalDecay, kBalOther, kBalNTerms };
        void AddBalance(BalanceTerm term, G4double e) { fBalance[term] += e; }
        //Beam-line material (BL_* volumes): energy in the veto and trigger scintillators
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

    // Scalar ntuple columns are filled by name, not by number:
    // RunAction registers the id of each column (SetColumnId),
    // EventAction looks it up (ColumnId) when it fills the ntuple.
    // Adding or removing a column never changes the ids of the others.
    static const char* BalanceName(G4int term);
    //Energy a particle can still give to the medium (definition and table
    //in DREMTubesEventAction.cc): K for nucleons/nuclei and e-, K + m - m_p
    //for hyperons, K + m + |B| m_p for antibaryons, K + 2 m_e for e+,
    //K + m for everything else
    static G4double AvailableEnergy(const G4ParticleDefinition* def, G4double ekin);
    void SetColumnId(const std::string& name, G4int id);
    G4int ColumnId(const std::string& name) const;
    //

    private:
        const DREMTubesDetectorConstruction& fDetector;
        static std::atomic<G4long> fRunSeed;
        G4bool fSavePrimaryDirection = false;
        G4double  ScinFiberTotal = 0.;
        G4double  ScinFiberIonizing = 0.;
        G4double  CherFiberTotal = 0.;
        G4double  CherFiberIonizing = 0.;
        G4int     NofCherDet; //Number of Cherenkov p.e. detected
    	G4int     NofScinDet; //Number of Scintillating p.e. detected
        G4double  BLVetoE = 0.;
        G4double  BLTrigE = 0.;
        G4double  EnergyDepCalo;  //Energy deposited in the calorimeter (tubes + air of its structure; no invisible energy)
        //G4double  EscapedEnergy; //Energy deposited in leakage absorber
        G4double  EscapedEnergyl; //Energy deposited in leakage lateral absorber
        G4double  EscapedEnergyd; //Energy deposited in leakage longitudinal absorber
        G4double BackscatterEnergy; //Energy from backscattering particles
	G4double  PSEnergy;
        G4double  TRX[3]{-9999.,-9999.,-9999.}, TRY[3]{-9999.,-9999.,-9999.}, TR3DirX{-9999.}, TR3DirY{-9999.};
        G4int     NChTR3{0};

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

        std::array<G4double, kBalNTerms> fBalance{};
        std::map<std::string, G4int> fColumnId; //Ids of the scalar ntuple columns, by name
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
inline void DREMTubesEventAction::AddBackscatterEnergy(G4double energy){
    BackscatterEnergy += energy;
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

inline void DREMTubesEventAction::AddVecLeakCounter(G4int LCID, G4double de) {
    VecLeakCounter.at(LCID) += de;
}

inline void DREMTubesEventAction::AddScinFiberDeposit(G4double total, G4double ionizing){
    ScinFiberTotal += total;
    ScinFiberIonizing += ionizing;
}

inline void DREMTubesEventAction::AddCherFiberDeposit(G4double total, G4double ionizing){
    CherFiberTotal += total;
    CherFiberIonizing += ionizing;
}

inline void DREMTubesEventAction::Addenergy(G4double de){
    EnergyDepCalo += de;
}

inline void DREMTubesEventAction::AddPSEnergy(G4double de){
    PSEnergy += de;
}
#endif

//**************************************************