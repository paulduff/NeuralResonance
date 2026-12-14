using System;
using NeuralResonanceEngine.Protocol;
using NeuralResonanceEngine.Shared.Contracts;

internal sealed class ModelNeuron
{
	public const string DynamicsVersion = "substrate-energy-olivary-v4";
	private readonly HodgkinHuxleyMembrane? _hh;
	private readonly OlivaryMembrane? _olive;
	private readonly OlivarySynapticContacts? _oliveSynapses;
	private readonly PurkinjeClimbingCompartment? _purkinjeClimbing;
	internal OlivaryMembrane? Olive => _olive;
	internal double BasalDendriteVoltageMv => _basalDendriteVoltage;
	internal double LearningDendriteVoltageMv => _purkinjeClimbing?.VoltageMv ?? _basalDendriteVoltage;
	internal double MaximumIntegrationStepMs => _olive is not null || _purkinjeClimbing is not null ? .125 : _hh is not null ? 1 : 100;
	private readonly NeuronModelKind _modelKind;

	private readonly StructureCircuitProfile _circuitProfile;

	private readonly IntracellularMicrotubuleState _microtubules;

	private readonly NeuronSubtypeProfile _subtype;

	private readonly ReceptorProfile _receptors;

	private double _v;

	private double _u;

	private double _phase;

	private double _ampaCurrent;

	private double _nmdaCurrent;

	private double _gabaACurrent;

	private double _gabaBCurrent;

	private double _metabotropicGlutamateCurrent;

	private double _dopamineD1Current;

	private double _dopamineD2Current;

	private double _serotonin5Ht1Current;

	private double _serotonin5Ht2Current;

	private double _nicotinicCurrent;

	private double _muscarinicCurrent;

	private double _adrenergicAlphaCurrent;

	private double _adrenergicBetaCurrent;

	private double _pacemakerExcitatoryDrive;

	private double _pacemakerInhibitoryDrive;

	private double _aisVoltage;

	private double _basalDendriteVoltage;

	private double _apicalDendriteVoltage;

	private double _calciumTrace;

	private double _adaptationCurrent;

	private double _relativeRefractoryScale;

	private double _refractoryMs;

	private double _dendriticPlateauTrace;

	private double _proximalClusterTrace;

	private double _distalClusterTrace;

	private double _plateauRecoveryMs;

	private double _homeostaticActivityTrace;

	private double _homeostaticExcitabilityBias;

	private double _homeostaticInhibitoryBias;

	private readonly NeuralEnergyBudget _energy = new();
	private NeuralSubstrateSupply _substrates = NeuralSubstrateSupply.ReferenceBath;
	public NeuralEnergyBudget Energy => _energy;
	public string SupplySource => _substrates.Source;
	public void SetSubstrateSupply(NeuralSubstrateSupply supply)
	{
		if (!supply.IsValid) throw new ArgumentException("Invalid neural substrates", nameof(supply));
		_substrates = supply;
	}
	private double _metabolicReserve => _energy.Reserve;



	private double _astrocyteGlutamateLoad;

	private double _astrocytePotassiumLoad;

	private double _astrocyteLactateSupport;

	private double _striatalUpStateTrace;

	private double _lastNetSynapticCurrent;

	private readonly NeuromodState _localNeuromodState = new();

	private float _localRewardSignal;

	public int Index { get; }

	public string Id { get; }

	public bool IsActive { get; private set; }

	public float FiringRateHz { get; private set; }

	public float ActivityTrace { get; private set; }

	public float MembranePotentialMillivolts => FiniteFloat(_v, -72f);

	// Read the actual integrator values. Public float telemetry may round a
	// small response or replace a nonfinite value with a display fallback.
	internal (double VoltageMv, double NetSynapticCurrent) ObserveIntegratedMembrane() => (_v, _lastNetSynapticCurrent);

	public float NetSynapticCurrent => FiniteFloat(_lastNetSynapticCurrent, 0f);

	public float StriatalUpStateTrace => FiniteFloat(_striatalUpStateTrace, 0f);

	public StructureId PreferredTarget { get; private set; }

	public NTEnum PreferredNt { get; private set; }

	public CorticalPopulation? CorticalPopulationKind { get; }

	public float MicrotubulePlasticitySupport => FiniteFloat(_microtubules.PlasticitySupport, 1f);

	public float MicrotubuleTracePersistenceSupport => FiniteFloat(_microtubules.TracePersistenceSupport, 1f);

	public float CalciumPlasticitySupport => FiniteFloat(
		Math.Clamp((0.97 + _calciumTrace * 0.06 + _dendriticPlateauTrace * 0.055) * (0.88 + _metabolicReserve * 0.12), 0.84, 1.08),
		1f);

	public string MicrotubuleMode => _microtubules.Mode;

	public bool MicrotubuleEnabled => _microtubules.Enabled;

	public bool MicrotubuleExperimental => _microtubules.ExperimentalQuantumTermsEnabled;

	public float MicrotubuleStability => FiniteFloat(_microtubules.Stability, 0.58f);

	public float MicrotubuleSpineInvasionEligibility => FiniteFloat(_microtubules.SpineInvasionEligibility, 0.08f);

	public float MicrotubuleTransportSupport => FiniteFloat(_microtubules.TransportSupport, 0.52f);

	public float MicrotubuleOpticalCollectiveBias => FiniteFloat(_microtubules.OpticalCollectiveBias, 0f);

	public float MicrotubuleRadicalPairSensitivity => FiniteFloat(_microtubules.RadicalPairSensitivity, 0f);

	public float MicrotubuleIntegrationGain => FiniteFloat(_microtubules.IntegrationGain, 1f);

	public NeuromodState LocalNeuromodState => _localNeuromodState;

	public float LocalRewardSignal => _localRewardSignal;

	public ModelNeuron(int index, string neuronModel, StructureCircuitProfile circuitProfile, OlivaryParameters? oliveParameters = null)
	{
		Index = index;
		Id = $"n-{index:000}";
		_circuitProfile = circuitProfile;
		PreferredTarget = circuitProfile.DefaultTarget;
		CorticalPopulationKind = CorticalLaminarTopology.IsCorticalStructure(circuitProfile.StructureId)
			? CorticalLaminarTopology.PopulationForNeuron(index)
			: null;
		PreferredNt = CorticalPopulationKind is { } corticalPopulation
			? CorticalLaminarTopology.NeurotransmitterFor(corticalPopulation)
			: circuitProfile.DefaultNt;
		_microtubules = IntracellularMicrotubuleState.Create(index);
		_subtype = NeuronSubtypeProfile.For(circuitProfile, index);
		_receptors = ReceptorProfile.For(circuitProfile, index);
		_modelKind = ParseModel(neuronModel);
		_v = _subtype.RestingPotential;
		if (_modelKind == NeuronModelKind.Hh && circuitProfile.StructureId == StructureId.InferiorOlive)
		{
			_olive = new OlivaryMembrane(oliveParameters);
			_oliveSynapses = new OlivarySynapticContacts();
			_v = _olive.SomaVoltage;
		}
		_hh = _modelKind == NeuronModelKind.Hh && _olive is null ? new HodgkinHuxleyMembrane(_v, HcnChannelProfile.For(circuitProfile.StructureId), SlowInwardChannelProfile.For(circuitProfile.StructureId)) : null;
		_aisVoltage = _subtype.RestingPotential;
		_basalDendriteVoltage = _subtype.RestingPotential - 3.0;
		_apicalDendriteVoltage = _subtype.RestingPotential - 3.0;
		if (circuitProfile.StructureId == StructureId.PurkinjeCellLayer)
			_purkinjeClimbing = new(_basalDendriteVoltage);
		_phase = (double)index * 0.017;
	}

	public void Integrate(SpikeMessage spike, double dtMs)
	{
		var quanta = float.IsFinite(spike.VesicleQuanta)
			? Math.Clamp(spike.VesicleQuanta, 0.01f, 5f)
			: 0.01f;
		if (_oliveSynapses is not null && spike.Neurotransmitter is NTEnum.GLUTAMATE or NTEnum.GABA)
		{
			// Contact weights arrive as quanta. No generic receptor gain or voltage kick.
			_oliveSynapses.Release(spike, quanta);
			_microtubules.ObserveSynapticInput(spike.Neurotransmitter, quanta, _localNeuromodState, dtMs);
			return;
		}
		if (_purkinjeClimbing is not null && spike.SourceStructure == StructureId.InferiorOlive && spike.Neurotransmitter == NTEnum.GLUTAMATE)
		{
			_purkinjeClimbing.Release(spike);
			_microtubules.ObserveSynapticInput(spike.Neurotransmitter, quanta, _localNeuromodState, dtMs);
			return;
		}
		IntegrateReceptors(spike, quanta, dtMs);
	}

	internal CorticalReceptorState CaptureCorticalReceptors() => new(_ampaCurrent, _nmdaCurrent,
		_metabotropicGlutamateCurrent, _basalDendriteVoltage, _apicalDendriteVoltage,
		_proximalClusterTrace, _distalClusterTrace, _microtubules.RecentExcitatoryDrive);

	internal void IntegrateCorticalPrecision(SpikeMessage spike, double localEffectiveQuanta, double dtMs)
	{
		if (!CorticalLaminarTopology.IsCorticalStructure(_circuitProfile.StructureId) ||
			spike.TargetStructure != _circuitProfile.StructureId || spike.Neurotransmitter != NTEnum.GLUTAMATE ||
			spike.IsSyntheticBackground || !double.IsFinite(localEffectiveQuanta) ||
			localEffectiveQuanta < (double).05f || localEffectiveQuanta > 5)
			throw new ArgumentException("Exact local efficacy requires an explicit cortical glutamate input.");
		IntegrateReceptors(spike, localEffectiveQuanta, dtMs);
	}

	private void IntegrateReceptors(SpikeMessage spike, double quanta, double dtMs)
	{
		var feedbackScale = spike.IsFeedback ? _circuitProfile.FeedbackAttenuation : 1.0;
		switch (spike.Neurotransmitter)
		{
		case NTEnum.GLUTAMATE:
			_ampaCurrent += (double)quanta * 8.6 * _receptors.AmpaWeight * feedbackScale;
			_nmdaCurrent += (double)quanta * 4.2 * _subtype.NmdaWeight * _receptors.NmdaWeight * feedbackScale;
			_metabotropicGlutamateCurrent += (double)quanta * 0.62 * _receptors.MetabotropicGlutamateWeight * feedbackScale;
			_basalDendriteVoltage += (double)quanta * 0.18 * feedbackScale;
			_apicalDendriteVoltage += (double)quanta * (spike.IsFeedback ? 0.24 : 0.12) * feedbackScale + _metabotropicGlutamateCurrent * 0.004;
			_proximalClusterTrace = Math.Clamp(_proximalClusterTrace + (double)quanta * (spike.IsFeedback ? 0.015 : 0.025) * feedbackScale, 0.0, 1.4);
			_distalClusterTrace = Math.Clamp(_distalClusterTrace + (double)quanta * (spike.IsFeedback ? 0.032 : 0.014) * feedbackScale, 0.0, 1.4);
			break;
		case NTEnum.GABA:
			_gabaACurrent += (double)quanta * 9.8 * _receptors.GabaAWeight * feedbackScale;
			_gabaBCurrent += (double)quanta * 3.8 * _receptors.GabaBWeight * feedbackScale;
			_basalDendriteVoltage -= (double)quanta * 0.16 * feedbackScale;
			_apicalDendriteVoltage -= (double)quanta * (0.15 + 0.05 * _receptors.GabaBWeight) * feedbackScale;
			_proximalClusterTrace *= Math.Exp(0.0 - (double)quanta * 0.035 * feedbackScale);
			_distalClusterTrace *= Math.Exp(0.0 - (double)quanta * (0.035 + 0.02 * _receptors.GabaBWeight) * feedbackScale);
			break;
		case NTEnum.DOPAMINE:
			_dopamineD1Current += (double)quanta * 0.48 * _receptors.DopamineD1Weight * feedbackScale;
			_dopamineD2Current += (double)quanta * 0.34 * _receptors.DopamineD2Weight * feedbackScale;
			break;
		case NTEnum.SEROTONIN:
			_serotonin5Ht1Current += (double)quanta * 0.42 * _receptors.Serotonin5Ht1Weight * feedbackScale;
			_serotonin5Ht2Current += (double)quanta * 0.28 * _receptors.Serotonin5Ht2Weight * feedbackScale;
			break;
		case NTEnum.ACETYLCHOLINE:
			_nicotinicCurrent += (double)quanta * 0.58 * _receptors.NicotinicWeight * feedbackScale;
			_muscarinicCurrent += (double)quanta * 0.38 * _receptors.MuscarinicWeight * feedbackScale;
			break;
		case NTEnum.NOREPINEPHRINE:
			_adrenergicBetaCurrent += (double)quanta * 0.66 * _receptors.AdrenergicBetaWeight * feedbackScale;
			_adrenergicAlphaCurrent += (double)quanta * 0.34 * _receptors.AdrenergicAlphaWeight * feedbackScale;
			break;
		default:
			_ampaCurrent += (double)quanta * 6.0 * _receptors.AmpaWeight * feedbackScale;
			_metabotropicGlutamateCurrent += (double)quanta * 0.22 * _receptors.MetabotropicGlutamateWeight * feedbackScale;
			_basalDendriteVoltage += (double)quanta * 0.1 * feedbackScale;
			break;
		}
		UpdateLocalNeuromodulation();
		_microtubules.ObservePreciseSynapticInput(spike.Neurotransmitter, quanta, _localNeuromodState, dtMs);
		_basalDendriteVoltage = Math.Clamp(_basalDendriteVoltage, -85.0, -35.0);
		_apicalDendriteVoltage = Math.Clamp(_apicalDendriteVoltage, -85.0, -35.0);
	}

	public void IntegrateIntrinsicDrive(float excitatory, float inhibitory)
	{
		if (_olive is not null) return; // intrinsic activity comes from membrane channels
		if (excitatory > 0f)
		{
			_ampaCurrent += Math.Clamp(excitatory, 0f, 1f) * 2.2;
			_nmdaCurrent += Math.Clamp(excitatory, 0f, 1f) * 0.65;
		}

		if (inhibitory > 0f)
		{
			_gabaACurrent += Math.Clamp(inhibitory, 0f, 1f) * 2.4;
			_gabaBCurrent += Math.Clamp(inhibitory, 0f, 1f) * 0.55;
		}
	}

	public void IntegratePacemakerDrive(float excitatory, float inhibitory)
	{
		if (_olive is not null) return;
		_pacemakerExcitatoryDrive = Math.Clamp(
			_pacemakerExcitatoryDrive + Math.Max(0f, excitatory),
			0.0,
			2.0);
		_pacemakerInhibitoryDrive = Math.Clamp(
			_pacemakerInhibitoryDrive + Math.Max(0f, inhibitory),
			0.0,
			2.0);
	}

	public bool Step(double dtMs)
	{
		dtMs = double.IsFinite(dtMs) && dtMs > 0.0 ? Math.Min(dtMs, 100.0) : 1.0;
		if ((_hh is not null || _olive is not null) && dtMs > 1.0)
			throw new ArgumentOutOfRangeException(nameof(dtMs), "HH spike events require at most 1 ms outer intervals; StructureEngine substeps its host ticks.");
		StabilizeDynamicState();
		AdvanceSynapticKinetics(dtMs);
		UpdateLocalNeuromodulation();
		if (_olive is not null) return StepOlive(dtMs);
		AdvanceGlialSupport(dtMs);
		var neuromod = _localNeuromodState;
		var excitabilityGain = (1.0 + 0.16 * (double)neuromod.NorepinephrineLevel + 0.1 * (double)neuromod.AcetylcholineLevel) * _circuitProfile.ExcitabilityScale;
		var dopamineGate = 1.0 + 0.08 * (double)neuromod.DopamineLevel;
		var inhibitoryGain = (1.0 + 0.75 * (double)neuromod.SerotoninLevel + 0.4 * (double)neuromod.AcetylcholineLevel) * _circuitProfile.InhibitoryScale * _subtype.InhibitorySensitivity;
		excitabilityGain *= 1.0 + _homeostaticExcitabilityBias;
		inhibitoryGain *= 1.0 + _homeostaticInhibitoryBias;

		var receptorExcitability = 1.0 + Math.Clamp(
			_dopamineD1Current * 0.035
			+ _nicotinicCurrent * 0.045
			+ _adrenergicBetaCurrent * 0.04
			+ _serotonin5Ht2Current * 0.018
			- _dopamineD2Current * 0.028
			- _serotonin5Ht1Current * 0.038
			- _muscarinicCurrent * 0.012,
			-0.3,
			0.42);
		var receptorInhibition = 1.0 + Math.Clamp(
			_gabaBCurrent * 0.002
			+ _serotonin5Ht1Current * 0.035
			+ _dopamineD2Current * 0.018
			+ _adrenergicAlphaCurrent * 0.018
			- _nicotinicCurrent * 0.012,
			-0.18,
			0.36);
		excitabilityGain *= receptorExcitability;
		inhibitoryGain *= receptorInhibition;
		inhibitoryGain = Math.Max(0.35, inhibitoryGain);
		var phasicDrive = Math.Clamp(
			_dopamineD1Current * 0.18
			- _dopamineD2Current * 0.1
			- _serotonin5Ht1Current * 0.16
			+ _serotonin5Ht2Current * 0.08
			+ _nicotinicCurrent * 0.2
			+ _muscarinicCurrent * 0.07
			+ _adrenergicBetaCurrent * 0.22
			- _adrenergicAlphaCurrent * 0.08
			+ _metabotropicGlutamateCurrent * 0.05,
			-3.0,
			3.0);

		_phase = (_phase + (0.011 + (double)Index * 3E-05) * dtMs) % (Math.PI * 2.0);
		if (_phase > Math.PI * 2.0)
		{
			_phase -= Math.PI * 2.0;
		}

		var tonicDrive = ((0.82 + 0.38 * Math.Sin(_phase)) * _circuitProfile.TonicDrive * _subtype.TonicDriveScale) * (1.0 - 0.18 * (double)neuromod.SerotoninLevel);
		tonicDrive += Math.Clamp(_metabotropicGlutamateCurrent * 0.012 + _muscarinicCurrent * 0.018 + _adrenergicBetaCurrent * 0.016 - _serotonin5Ht1Current * 0.018, -0.35, 0.55);
		tonicDrive = Math.Max(0.15, tonicDrive);
		var nmdaVoltageRelief = 1.0 / (1.0 + 0.28 * Math.Exp(-0.062 * _v));
		var excitatorySynCurrent = _ampaCurrent + (_nmdaCurrent * nmdaVoltageRelief) + _metabotropicGlutamateCurrent * 0.35;
		var inhibitorySynCurrent = (_gabaACurrent * 1.05) + (_gabaBCurrent * 0.85);
		if (_hh is not null)
		{
			// Explicit provisional conductance conversion: preserve the old receptor
			// amplitudes at -65 mV, then respect reversal potentials as V changes.
			excitatorySynCurrent *= -_v / 65.0;
			inhibitorySynCurrent = _gabaACurrent * 1.05 * (_v + 80) / 15.0 + _gabaBCurrent * .85 * (_v + 95) / 30.0;
		}
		// The reference HH membrane uses microamp/cm^2 with Cm=1. The former
		// 2000-unit drive saturated the AIS shortcut and concealed receptor input.
		// 12 is an explicit provisional normalized-drive conversion, NOT a measured
		// cerebellar conductance or a claim of physiological calibration.
		var pacemakerCurrentScale = _modelKind == NeuronModelKind.Hh ? 12.0 : 30.0;
		var intrinsicMembraneCurrent =
			(_pacemakerExcitatoryDrive * pacemakerCurrentScale) -
			(_pacemakerInhibitoryDrive * 24.0 * inhibitoryGain);
		var netSynCurrent = excitatorySynCurrent - (inhibitorySynCurrent * inhibitoryGain) + phasicDrive + intrinsicMembraneCurrent;
		if (_circuitProfile.StructureId == StructureId.Striatum)
		{
			AdvanceStriatalUpState(
				dtMs,
				excitatorySynCurrent,
				inhibitorySynCurrent,
				neuromod,
				ref netSynCurrent);
		}
		// HH uses an actual K conductance inside its coupled solver. Reduced LIF/
		// Izh cells use the corresponding outward-current approximation.
		if (_hh is null) netSynCurrent -= _energy.PotassiumConductance * (_v + 77);
		netSynCurrent -= _astrocytePotassiumLoad * 0.22;
		_lastNetSynapticCurrent = netSynCurrent;
		excitabilityGain *= _microtubules.IntegrationGain;
		AdvanceCompartmentalBiology(dtMs, neuromod, nmdaVoltageRelief, excitatorySynCurrent, inhibitorySynCurrent, tonicDrive, phasicDrive, inhibitoryGain, excitabilityGain, ref netSynCurrent, out var thresholdOffset);
		if (_purkinjeClimbing is not null)
		{
			_purkinjeClimbing.Advance(dtMs,_basalDendriteVoltage);
			netSynCurrent+=_purkinjeClimbing.MeanAxialCurrent;
			_lastNetSynapticCurrent=netSynCurrent;
		}
		var canSpike = _refractoryMs <= 0.0;

		switch (_modelKind)
		{
		case NeuronModelKind.Lif:
			_v += dtMs * (((_subtype.RestingPotential - _v) + (netSynCurrent + tonicDrive) * excitabilityGain) / (20.0 * _subtype.SomaTimeScale));
			var lifThreshold = (-50.0 / dopamineGate) + thresholdOffset + _subtype.ThresholdOffset;
			IsActive = canSpike && (_aisVoltage >= lifThreshold || _v >= lifThreshold + 1.0);
			if (IsActive)
			{
				RegisterSpike(_subtype.RestingPotential, dopamineGate);
			}
			break;
		case NeuronModelKind.Hh:
		{
			var otherCurrent = netSynCurrent - (excitatorySynCurrent - inhibitorySynCurrent * inhibitoryGain) + tonicDrive;
			IsActive = _hh!.Advance(dtMs, otherCurrent * excitabilityGain,
				(_ampaCurrent + _metabotropicGlutamateCurrent * .35) / 65 * excitabilityGain,
				_nmdaCurrent / 65 * excitabilityGain,
				_gabaACurrent * 1.05 / 15 * inhibitoryGain * excitabilityGain,
				_gabaBCurrent * .85 / 30 * inhibitoryGain * excitabilityGain,
				_energy.PotassiumConductance);
			_v = _hh.Voltage;
			if (IsActive) RegisterSpike(_v, dopamineGate, resetMembrane: false);
			break;
		}
		default:
			_v += dtMs * (0.04 * _v * _v + 5.0 * _v + 140.0 - _u + (netSynCurrent + tonicDrive) * excitabilityGain);
			_u += dtMs * (0.02 * (0.2 * _v - _u));
			var izhikevichThreshold = 30.0 + thresholdOffset + _subtype.ThresholdOffset;
			IsActive = canSpike && (_aisVoltage >= izhikevichThreshold || _v >= izhikevichThreshold);
			if (IsActive)
			{
				_u += 8.0 * dopamineGate;
				RegisterSpike(_subtype.RestingPotential, dopamineGate);
			}
			break;
		}

		_pacemakerExcitatoryDrive = 0.0;
		_pacemakerInhibitoryDrive = 0.0;
		StabilizeDynamicState();
		// Physical-time exponential spike-density estimates. Impulses have fixed
		// area; their size does not grow when the integration step is widened.
		const double activityTauMs = 20.0;
		const double rateTauMs = 100.0;
		ActivityTrace = (float)(ActivityTrace * Math.Exp(-dtMs / activityTauMs) + (IsActive ? 1.0 / activityTauMs : 0.0));
		FiringRateHz = (float)(FiringRateHz * Math.Exp(-dtMs / rateTauMs) + (IsActive ? 1000.0 / rateTauMs : 0.0));
		AdvanceHomeostaticPlasticity(dtMs);
		AdvanceMetabolicState(dtMs, neuromod, excitatorySynCurrent, inhibitorySynCurrent);
		_microtubules.Advance(dtMs, neuromod, excitatorySynCurrent, netSynCurrent, ActivityTrace, IsActive);
		return IsActive;
	}

	private bool StepOlive(double dtMs)
	{
		// Synapses, membrane and energy evolve together below the host time step.
		// Generic tonic/AIS/homeostatic drives are bypassed.
		var result=OlivaryIntegration.Advance(dtMs,_olive!,_oliveSynapses!,_energy,_substrates);
		IsActive=result.Fired;
		_v = _olive!.SomaVoltage;
		_aisVoltage = _olive.AxonVoltage;
		_basalDendriteVoltage = _apicalDendriteVoltage = _olive.DendriteVoltage;
		_lastNetSynapticCurrent = result.MeanSynapticCurrent;
		ActivityTrace = (float)(ActivityTrace*Math.Exp(-dtMs/20)+(IsActive?1.0/20:0));
		FiringRateHz = (float)(FiringRateHz*Math.Exp(-dtMs/100)+(IsActive?10:0));
		_microtubules.Advance(dtMs,_localNeuromodState,Math.Max(0,_lastNetSynapticCurrent),_lastNetSynapticCurrent,ActivityTrace,IsActive);
		return IsActive;
	}

	private void AdvanceStriatalUpState(
		double dtMs,
		double excitatorySynCurrent,
		double inhibitorySynCurrent,
		NeuromodState neuromod,
		ref double netSynCurrent)
	{
		// Medium-spiny neurons require convergent corticostriatal or thalamostriatal
		// input to leave their hyperpolarized down state. NMDA/metabotropic currents
		// persist that depolarization long enough for successive biological volleys
		// to cooperate; neither this state nor its receptor bias selects an action.
		var convergentExcitation = Math.Clamp(
			(excitatorySynCurrent + (_proximalClusterTrace * 8.0) + (_distalClusterTrace * 5.0) -
			 (inhibitorySynCurrent * 0.55) - 3.0) / 24.0,
			0.0,
			1.0);
		var onset = 1.0 - Math.Exp(0.0 - dtMs / 36.0);
		var decay = Math.Exp(0.0 - dtMs / 260.0);
		_striatalUpStateTrace = Math.Clamp(
			Math.Max(_striatalUpStateTrace * decay, convergentExcitation * onset),
			0.0,
			1.0);

		var d1Dominant = _receptors.DopamineD1Weight > _receptors.DopamineD2Weight;
		var dopamineBias = d1Dominant
			? 1.0 + (neuromod.DopamineLevel * 0.22)
			: 1.0 - (neuromod.DopamineLevel * 0.14);
		netSynCurrent += _striatalUpStateTrace * 10.5 * dopamineBias;
	}

	private void UpdateLocalNeuromodulation()
	{
		var dopamineD1 = Math.Max(0.0, _dopamineD1Current);
		var dopamineD2 = Math.Max(0.0, _dopamineD2Current);
		_localNeuromodState.DopamineLevel =
			(float)Math.Clamp((dopamineD1 + dopamineD2) / 1.60, 0.0, 1.0);
		_localNeuromodState.SerotoninLevel = (float)Math.Clamp(
			(Math.Max(0.0, _serotonin5Ht1Current) +
			 Math.Max(0.0, _serotonin5Ht2Current)) / 1.40, 0.0, 1.0);
		_localNeuromodState.AcetylcholineLevel = (float)Math.Clamp(
			(Math.Max(0.0, _nicotinicCurrent) +
			 Math.Max(0.0, _muscarinicCurrent)) / 1.60, 0.0, 1.0);
		_localNeuromodState.NorepinephrineLevel = (float)Math.Clamp(
			(Math.Max(0.0, _adrenergicAlphaCurrent) +
			 Math.Max(0.0, _adrenergicBetaCurrent)) / 1.60, 0.0, 1.0);

		// D1/D2 balance carries appetitive teaching while local 5-HT receptor
		// balance can carry aversive teaching. Both signals exist only where the
		// corresponding neurotransmitter spikes reached this neuron.
		// D2 currents decay more slowly than D1 currents, so compare decay-adjusted
		// receptor occupancy. Without this correction, a sustained VTA burst would
		// eventually look aversive even in a D1-dominant neuron.
		var dopamineTeaching = (dopamineD1 - (dopamineD2 * 0.70)) / 0.80;
		var serotoninTeaching =
			(Math.Max(0.0, _serotonin5Ht2Current) -
			 Math.Max(0.0, _serotonin5Ht1Current)) / 0.70;
		_localRewardSignal =
			(float)Math.Clamp(dopamineTeaching + serotoninTeaching, -1.0, 1.0);
	}

	private void AdvanceHomeostaticPlasticity(double dtMs)
	{
		var activityDecay = Math.Exp(0.0 - dtMs / 60000.0);
		_homeostaticActivityTrace = Math.Clamp(_homeostaticActivityTrace * activityDecay + (double)ActivityTrace * (1.0 - activityDecay), 0.0, 1.0);
		var targetActivity = SelectHomeostaticTargetActivity();
		var error = targetActivity - _homeostaticActivityTrace;
		var learningRate = 1.0 - Math.Exp(0.0 - dtMs / 120000.0);
		_homeostaticExcitabilityBias = Math.Clamp(_homeostaticExcitabilityBias + error * learningRate * 0.9, -0.18, 0.22);
		_homeostaticInhibitoryBias = Math.Clamp(_homeostaticInhibitoryBias - error * learningRate * 0.7, -0.15, 0.2);
	}

	private double SelectHomeostaticTargetActivity()
	{
		return _circuitProfile.StructureId switch
		{
			StructureId.Snc or StructureId.Vta or StructureId.LocusCoeruleus or StructureId.RapheNuclei or StructureId.NucleusBasalis or StructureId.PedunculopontineNucleus or StructureId.LaterodorsalTegmentalNucleus => 0.035,
			StructureId.Striatum or StructureId.NucleusAccumbens => 0.045,
			StructureId.GPe or StructureId.GPi or StructureId.Snr or StructureId.Trn => 0.075,
			StructureId.CerebellarGranule => 0.04,
			StructureId.PurkinjeCellLayer => 0.09,
			StructureId.DentateNucleus or StructureId.InterposedNuclei or StructureId.FastigialNucleus => 0.065,
			_ when _circuitProfile.DefaultNt == NTEnum.GABA => 0.08,
			_ => 0.06,
		};
	}

	private void AdvanceMetabolicState(double dtMs, NeuromodState neuromod, double excitatorySynCurrent, double inhibitorySynCurrent)
	{
		// Absolute ionic load: opposite currents must not cancel their energy cost.
		var synapticLoad = (Math.Abs(excitatorySynCurrent) + Math.Abs(inhibitorySynCurrent) + (_hh?.AdditionalIonicLoad ?? 0) + (_purkinjeClimbing?.MeanAbsoluteCurrent ?? 0)) * dtMs * .000002;
		var spikeCost = IsActive ? .0028 : 0;
		var plasticityCost = (_calciumTrace + _dendriticPlateauTrace) * dtMs * .000012;
		_energy.Advance(dtMs, spikeCost + synapticLoad + plasticityCost, _substrates);
	}

	private void AdvanceGlialSupport(double dtMs)
	{
		var glutamateLoadDecay = Math.Exp(0.0 - dtMs / 1800.0);
		var potassiumLoadDecay = Math.Exp(0.0 - dtMs / 2400.0);
		var lactateDecay = Math.Exp(0.0 - dtMs / 30000.0);
		var excitatoryLoad = Math.Clamp((_ampaCurrent + _nmdaCurrent + _metabotropicGlutamateCurrent) * dtMs * 0.000006, 0.0, 0.035);
		_astrocyteGlutamateLoad = Math.Clamp(_astrocyteGlutamateLoad * glutamateLoadDecay + excitatoryLoad, 0.0, 1.0);
		_astrocytePotassiumLoad = Math.Clamp(_astrocytePotassiumLoad * potassiumLoadDecay + (IsActive ? 0.025 : 0.0) + (double)ActivityTrace * 0.001 * dtMs, 0.0, 1.0);
		var restOpportunity = Math.Clamp(1.0 - (double)ActivityTrace * 5.0, 0.0, 1.0);
		_astrocyteLactateSupport = Math.Clamp(_astrocyteLactateSupport * lactateDecay + restOpportunity * (1.0 - lactateDecay), 0.0, 1.0);
		var cleanup = Math.Clamp(_astrocyteGlutamateLoad * 0.012, 0.0, 0.11);
		// Fractions were calibrated per millisecond, not per Step invocation.
		_ampaCurrent *= Math.Pow(1.0 - cleanup, dtMs);
		_nmdaCurrent *= Math.Pow(1.0 - cleanup * 0.55, dtMs);
		_metabotropicGlutamateCurrent *= Math.Pow(1.0 - cleanup * 0.35, dtMs);
	}

	private void AdvanceCompartmentalBiology(double dtMs, NeuromodState neuromod, double nmdaVoltageRelief, double excitatorySynCurrent, double inhibitorySynCurrent, double tonicDrive, double phasicDrive, double inhibitoryGain, double excitabilityGain, ref double netSynCurrent, out double thresholdOffset)
	{
		var dendriticRest = _subtype.RestingPotential - 3.0;
		var dendriticLeak = Math.Exp(0.0 - dtMs / _subtype.DendriticTimeConstantMs);
		var dendriticInputTime = _subtype.DendriticTimeConstantMs * (1.0 - dendriticLeak);
		_basalDendriteVoltage = dendriticRest + (_basalDendriteVoltage - dendriticRest) * dendriticLeak + Math.Clamp(excitatorySynCurrent * 0.018 - inhibitorySynCurrent * inhibitoryGain * 0.012, -1.2, 1.8) * dendriticInputTime;
		_apicalDendriteVoltage = dendriticRest + (_apicalDendriteVoltage - dendriticRest) * dendriticLeak + Math.Clamp((_nmdaCurrent * nmdaVoltageRelief + _metabotropicGlutamateCurrent * 0.22) * 0.02 + phasicDrive * 0.04 - inhibitorySynCurrent * 0.008, -1.0, 1.6) * dendriticInputTime;
		_basalDendriteVoltage = Math.Clamp(_basalDendriteVoltage, -85.0, -35.0);
		_apicalDendriteVoltage = Math.Clamp(_apicalDendriteVoltage, -85.0, -35.0);

		_proximalClusterTrace *= Math.Exp(0.0 - dtMs / 38.0);
		_distalClusterTrace *= Math.Exp(0.0 - dtMs / 82.0);
		_plateauRecoveryMs = Math.Max(0.0, _plateauRecoveryMs - dtMs);
		var apicalDepolarisation = Math.Max(0.0, _apicalDendriteVoltage + 64.0) / 18.0;
		var basalDepolarisation = Math.Max(0.0, _basalDendriteVoltage + 64.0) / 20.0;
		var nmdaCoincidence = Math.Clamp((_nmdaCurrent * nmdaVoltageRelief + _metabotropicGlutamateCurrent * 0.18) / 54.0, 0.0, 1.0);
		var clusterCoincidence = Math.Clamp((_distalClusterTrace * 0.65) + (_proximalClusterTrace * 0.35), 0.0, 1.0);
		var inhibitoryShunt = Math.Clamp(inhibitorySynCurrent * inhibitoryGain / 80.0, 0.0, 0.9);
		var plateauDrive = Math.Clamp((nmdaCoincidence * 0.45 + clusterCoincidence * 0.35 + apicalDepolarisation * 0.16 + basalDepolarisation * 0.04) * (1.0 - inhibitoryShunt) * _subtype.PlateauGain, 0.0, 1.0);
		var plateauEntry = _plateauRecoveryMs <= 0.0 && plateauDrive > 0.58 ? (plateauDrive - 0.58) * 0.22 : 0.0;
		if (plateauEntry > 0.0)
		{
			_plateauRecoveryMs = 28.0;
		}
		_dendriticPlateauTrace = Math.Clamp(_dendriticPlateauTrace * Math.Exp(0.0 - dtMs / 125.0) + plateauEntry + plateauDrive * 0.006 * dtMs, 0.0, 1.0);
		var dendriticDrive = Math.Clamp(Math.Max(0.0, _basalDendriteVoltage - (_subtype.RestingPotential + 0.5)) * 0.1 + Math.Max(0.0, _apicalDendriteVoltage - (_subtype.RestingPotential + 0.5)) * 0.08 + _dendriticPlateauTrace * 3.0 * _subtype.PlateauGain, 0.0, 5.8);

		_adaptationCurrent *= Math.Exp(0.0 - dtMs / _subtype.AdaptationDecayMs);
		_calciumTrace = Math.Clamp(_calciumTrace * Math.Exp(0.0 - dtMs / 260.0) + (Math.Clamp((_nmdaCurrent * nmdaVoltageRelief + _metabotropicGlutamateCurrent * 0.12) / 2000.0, 0.0, 0.012) + _dendriticPlateauTrace * 0.004) * _subtype.CalciumGain * dtMs, 0.0, 1.0);
		_refractoryMs = Math.Max(0.0, _refractoryMs - dtMs);
		_relativeRefractoryScale *= Math.Exp(0.0 - dtMs / 25.0);

		netSynCurrent += dendriticDrive - _adaptationCurrent;
		var axonDrive = (netSynCurrent + tonicDrive) * excitabilityGain + phasicDrive - _adaptationCurrent * (0.5 + 0.2 * (double)neuromod.SerotoninLevel);
		_aisVoltage += dtMs * ((_v - _aisVoltage + axonDrive * _subtype.AisDriveScale) / 4.5);
		_aisVoltage = Math.Clamp(_aisVoltage, -90.0, 35.0);
		thresholdOffset = _relativeRefractoryScale * 4.0 + _adaptationCurrent * 0.3 + Math.Clamp(_serotonin5Ht1Current * 0.1 + _dopamineD2Current * 0.07 - _nicotinicCurrent * 0.08 - _adrenergicBetaCurrent * 0.08, -1.2, 1.4);
	}

	private void RegisterSpike(double resetVoltage, double dopamineGate, bool resetMembrane = true)
	{
		if (resetMembrane)
		{
			_v = resetVoltage;
			_aisVoltage = Math.Min(_aisVoltage, resetVoltage + 3.0);
			_refractoryMs = _subtype.RefractoryMs;
		}
		_relativeRefractoryScale = Math.Min(1.0, _relativeRefractoryScale + 0.55);
		// The reference HH gates supply their own spike recovery. Adding the
		// generic reset-model adaptation current here changes that reference model.
		if (resetMembrane) _adaptationCurrent = Math.Min(12.0, _adaptationCurrent + 2.2 * _subtype.AdaptationIncrementScale * dopamineGate);
		_calciumTrace = Math.Clamp(_calciumTrace + 0.055 * _subtype.CalciumGain, 0.0, 1.0);
	}

	private readonly record struct NeuronSubtypeProfile(
		double RestingPotential,
		double DendriticTimeConstantMs,
		double SomaTimeScale,
		double AisDriveScale,
		double ThresholdOffset,
		double AdaptationIncrementScale,
		double AdaptationDecayMs,
		double RefractoryMs,
		double PlateauGain,
		double CalciumGain,
		double InhibitorySensitivity,
		double NmdaWeight,
		double TonicDriveScale)
	{
		public static NeuronSubtypeProfile For(StructureCircuitProfile circuitProfile, int index)
		{
			if (CorticalLaminarTopology.IsCorticalStructure(circuitProfile.StructureId))
			{
				return SelectCorticalSubtype(CorticalLaminarTopology.PopulationForNeuron(index));
			}

			return circuitProfile.StructureId switch
			{
				StructureId.PurkinjeCellLayer => new NeuronSubtypeProfile(-66.0, 68.0, 0.9, 0.064, 3.0, 1.45, 260.0, 2.4, 0.75, 1.2, 1.25, 0.75, 0.82),
				StructureId.CerebellarGranule => new NeuronSubtypeProfile(-70.0, 30.0, 0.82, 0.1, -1.0, 0.65, 145.0, 1.2, 0.55, 0.82, 1.0, 0.8, 1.08),
				StructureId.CerebellarVermis or StructureId.CerebellarLobules or StructureId.DentateNucleus or StructureId.InterposedNuclei or StructureId.FastigialNucleus or StructureId.InferiorOlive => new NeuronSubtypeProfile(-67.0, 54.0, 0.95, 0.078, 0.8, 0.95, 220.0, 1.9, 0.85, 1.0, 1.12, 0.9, 0.94),
				StructureId.Striatum or StructureId.NucleusAccumbens => new NeuronSubtypeProfile(-72.0, 62.0, 1.15, 0.065, 4.0, 1.25, 310.0, 2.6, 0.88, 1.1, 1.35, 1.0, 0.66),
				StructureId.GPe or StructureId.GPi or StructureId.Stn or StructureId.Snr or StructureId.VentralPallidum or StructureId.Habenula => new NeuronSubtypeProfile(-68.0, 50.0, 1.0, 0.08, 1.0, 1.1, 215.0, 2.0, 0.78, 0.95, 1.25, 0.9, 0.82),
				StructureId.IntralaminarThalamus or StructureId.Trn or StructureId.Pulvinar or StructureId.MediodorsalThalamus or StructureId.MotorThalamus => new NeuronSubtypeProfile(-67.0, 45.0, 0.96, 0.08, 0.5, 0.78, 190.0, 1.7, 0.72, 0.95, 1.2, 0.86, 0.92),
				StructureId.NucleusBasalis or StructureId.PedunculopontineNucleus or StructureId.LaterodorsalTegmentalNucleus => new NeuronSubtypeProfile(-63.0, 72.0, 1.18, 0.074, -0.4, 0.72, 640.0, 2.2, 0.82, 1.25, 0.92, 1.08, 1.08),
				StructureId.Snc or StructureId.Vta or StructureId.LocusCoeruleus or StructureId.RapheNuclei => new NeuronSubtypeProfile(-63.0, 72.0, 1.35, 0.056, 2.5, 0.82, 520.0, 2.4, 0.72, 1.35, 1.1, 1.1, 0.76),
				StructureId.RedNucleus or StructureId.ParabrachialComplex or StructureId.PrincipalSensoryTrigeminalNucleus or StructureId.SpinalTrigeminalNucleus or StructureId.MesencephalicTrigeminalNucleus or StructureId.FacialMotorNucleus or StructureId.OculomotorNucleus or StructureId.HypoglossalNucleus => new NeuronSubtypeProfile(-66.0, 46.0, 0.92, 0.088, -0.2, 0.88, 205.0, 1.65, 0.76, 0.96, 1.08, 0.92, 1.02),
				StructureId.EntorhinalCortex or StructureId.DentateGyrus or StructureId.CA3 or StructureId.CA2 or StructureId.CA1 or StructureId.Subiculum or StructureId.Presubiculum or StructureId.Parasubiculum => new NeuronSubtypeProfile(-65.0, 58.0, 1.05, 0.082, -0.5, 1.05, 240.0, 1.9, 1.18, 1.15, 1.0, 1.18, 1.08),
				_ when circuitProfile.DefaultNt == NTEnum.GABA => new NeuronSubtypeProfile(-67.0, 42.0, 0.9, 0.092, -0.8, 0.8, 165.0, 1.4, 0.65, 0.9, 1.15, 0.78, 0.96),
				_ => SelectCorticalSubtype(index),
			};
		}

		private static NeuronSubtypeProfile SelectCorticalSubtype(int index)
			=> SelectCorticalSubtype(CorticalLaminarTopology.PopulationForNeuron(index));

		private static NeuronSubtypeProfile SelectCorticalSubtype(CorticalPopulation population)
		{
			return population switch
			{
				CorticalPopulation.Layer1Modulatory => new NeuronSubtypeProfile(-67.0, 62.0, 0.92, 0.072, 1.0, 0.75, 260.0, 1.9, 0.90, 1.00, 1.05, 1.05, 0.82),
				CorticalPopulation.Layer23Intratelencephalic => new NeuronSubtypeProfile(-65.0, 48.0, 1.00, 0.082, 0.0, 0.95, 220.0, 1.8, 1.05, 1.00, 1.00, 1.05, 1.00),
				CorticalPopulation.Layer4Input => new NeuronSubtypeProfile(-66.0, 38.0, 0.90, 0.095, -0.7, 0.78, 170.0, 1.45, 0.75, 0.90, 1.05, 0.88, 1.04),
				CorticalPopulation.Layer5PyramidalTract => new NeuronSubtypeProfile(-64.0, 72.0, 1.20, 0.060, 1.4, 1.25, 360.0, 2.2, 1.30, 1.18, 0.92, 1.22, 1.02),
				CorticalPopulation.Layer6Corticothalamic => new NeuronSubtypeProfile(-66.0, 60.0, 1.08, 0.072, 0.8, 1.15, 300.0, 2.0, 1.10, 1.08, 1.00, 1.15, 0.90),
				CorticalPopulation.PvInterneuron => new NeuronSubtypeProfile(-66.0, 30.0, 0.76, 0.110, -1.4, 0.62, 120.0, 1.1, 0.55, 0.82, 1.12, 0.70, 0.96),
				CorticalPopulation.SstInterneuron => new NeuronSubtypeProfile(-68.0, 58.0, 1.00, 0.075, 0.2, 1.15, 300.0, 2.1, 0.95, 1.00, 1.20, 0.92, 0.82),
				_ => new NeuronSubtypeProfile(-64.0, 42.0, 0.90, 0.095, -0.8, 0.72, 165.0, 1.4, 0.70, 0.95, 1.05, 0.80, 1.05)
			};
		}
	}

	private readonly record struct ReceptorProfile(
		double AmpaWeight,
		double NmdaWeight,
		double MetabotropicGlutamateWeight,
		double GabaAWeight,
		double GabaBWeight,
		double DopamineD1Weight,
		double DopamineD2Weight,
		double Serotonin5Ht1Weight,
		double Serotonin5Ht2Weight,
		double NicotinicWeight,
		double MuscarinicWeight,
		double AdrenergicAlphaWeight,
		double AdrenergicBetaWeight)
	{
		public static ReceptorProfile For(StructureCircuitProfile circuitProfile, int index)
		{
			if (CorticalLaminarTopology.IsCorticalStructure(circuitProfile.StructureId))
			{
				return SelectCorticalSubtype(CorticalLaminarTopology.PopulationForNeuron(index));
			}

			return circuitProfile.StructureId switch
			{
				StructureId.PurkinjeCellLayer => new ReceptorProfile(1.05, 0.72, 1.45, 1.25, 1.15, 0.55, 0.8, 0.9, 0.7, 0.55, 0.9, 0.8, 0.75),
				StructureId.CerebellarGranule => new ReceptorProfile(1.15, 0.85, 0.7, 0.9, 0.75, 0.45, 0.55, 0.65, 0.55, 0.55, 0.55, 0.6, 0.65),
				StructureId.CerebellarVermis or StructureId.CerebellarLobules or StructureId.DentateNucleus or StructureId.InterposedNuclei or StructureId.FastigialNucleus or StructureId.InferiorOlive => new ReceptorProfile(1.05, 0.95, 0.9, 1.05, 1.0, 0.65, 0.75, 0.8, 0.7, 0.7, 0.75, 0.75, 0.8),
				StructureId.Striatum or StructureId.NucleusAccumbens => SelectStriatalSubtype(index),
				StructureId.GPe or StructureId.GPi or StructureId.Stn or StructureId.Snr or StructureId.VentralPallidum or StructureId.Habenula => new ReceptorProfile(0.92, 1.02, 0.95, 1.05, 1.25, 0.75, 1.1, 0.92, 0.68, 0.7, 0.88, 0.88, 0.8),
				StructureId.IntralaminarThalamus or StructureId.Trn or StructureId.Pulvinar or StructureId.MediodorsalThalamus or StructureId.MotorThalamus => new ReceptorProfile(1.05, 0.9, 0.75, 1.15, 1.05, 0.7, 0.78, 0.85, 0.75, 1.05, 0.92, 0.82, 1.05),
				StructureId.Snc or StructureId.Vta or StructureId.LocusCoeruleus or StructureId.RapheNuclei or StructureId.NucleusBasalis or StructureId.PedunculopontineNucleus or StructureId.LaterodorsalTegmentalNucleus => new ReceptorProfile(0.9, 0.88, 0.82, 1.0, 1.1, 0.85, 1.28, 1.18, 0.72, 0.9, 1.12, 1.2, 0.88),
				StructureId.RedNucleus or StructureId.ParabrachialComplex or StructureId.PrincipalSensoryTrigeminalNucleus or StructureId.SpinalTrigeminalNucleus or StructureId.MesencephalicTrigeminalNucleus or StructureId.FacialMotorNucleus or StructureId.OculomotorNucleus or StructureId.HypoglossalNucleus => new ReceptorProfile(1.1, 0.98, 0.88, 1.08, 0.92, 0.62, 0.74, 0.82, 0.76, 0.86, 0.9, 0.88, 0.94),
				StructureId.EntorhinalCortex or StructureId.DentateGyrus or StructureId.CA3 or StructureId.CA2 or StructureId.CA1 or StructureId.Subiculum or StructureId.Presubiculum or StructureId.Parasubiculum => new ReceptorProfile(1.0, 1.25, 1.1, 0.95, 1.0, 0.85, 0.82, 0.92, 0.86, 1.1, 1.08, 0.8, 0.95),
				_ when circuitProfile.DefaultNt == NTEnum.GABA => new ReceptorProfile(1.15, 0.72, 0.7, 0.78, 0.82, 0.6, 0.72, 0.8, 0.65, 0.82, 0.78, 0.78, 0.86),
				_ => SelectCorticalSubtype(index),
			};
		}

		private static ReceptorProfile SelectStriatalSubtype(int index)
		{
			var d1Dominant = (index & 1) == 0;
			return new ReceptorProfile(0.9, 1.1, 1.05, 0.95, 1.3, d1Dominant ? 1.35 : 0.75, d1Dominant ? 0.75 : 1.35, 0.9, 0.75, 0.72, 0.95, 0.85, 0.82);
		}

		private static ReceptorProfile SelectCorticalSubtype(int index)
			=> SelectCorticalSubtype(CorticalLaminarTopology.PopulationForNeuron(index));

		private static ReceptorProfile SelectCorticalSubtype(CorticalPopulation population)
		{
			return population switch
			{
				CorticalPopulation.Layer1Modulatory => new ReceptorProfile(0.92, 1.08, 1.18, 1.05, 1.08, 0.72, 0.82, 0.92, 1.05, 1.16, 1.24, 1.05, 1.08),
				CorticalPopulation.Layer23Intratelencephalic => new ReceptorProfile(1.00, 1.12, 1.02, 1.00, 0.96, 0.88, 0.82, 0.86, 0.90, 1.00, 1.02, 0.92, 0.96),
				CorticalPopulation.Layer4Input => new ReceptorProfile(1.22, 0.92, 0.78, 1.08, 0.92, 0.62, 0.70, 0.78, 0.76, 1.08, 0.90, 0.88, 1.02),
				CorticalPopulation.Layer5PyramidalTract => new ReceptorProfile(0.96, 1.30, 1.16, 1.00, 1.10, 0.98, 0.82, 0.90, 0.88, 1.06, 1.12, 0.86, 1.00),
				CorticalPopulation.Layer6Corticothalamic => new ReceptorProfile(0.98, 1.18, 1.12, 1.06, 1.12, 0.82, 0.92, 0.86, 0.84, 1.02, 1.08, 0.92, 1.04),
				CorticalPopulation.PvInterneuron => new ReceptorProfile(1.24, 0.70, 0.68, 0.84, 0.76, 0.58, 0.68, 0.76, 0.66, 0.94, 0.74, 0.82, 0.94),
				CorticalPopulation.SstInterneuron => new ReceptorProfile(0.94, 1.02, 1.20, 0.92, 1.14, 0.70, 0.82, 0.94, 0.82, 0.86, 1.08, 0.92, 0.88),
				_ => new ReceptorProfile(1.06, 0.88, 0.82, 0.90, 0.86, 0.62, 0.72, 0.92, 1.12, 1.18, 1.22, 0.90, 1.00)
			};
		}
	}

	private void AdvanceSynapticKinetics(double dtMs)
	{
		DecayCurrent(ref _ampaCurrent, dtMs, 6.0);
		DecayCurrent(ref _nmdaCurrent, dtMs, 90.0);
		DecayCurrent(ref _metabotropicGlutamateCurrent, dtMs, 480.0);
		DecayCurrent(ref _gabaACurrent, dtMs, 10.0);
		DecayCurrent(ref _gabaBCurrent, dtMs, 120.0);
		DecayCurrent(ref _dopamineD1Current, dtMs, 260.0);
		DecayCurrent(ref _dopamineD2Current, dtMs, 420.0);
		DecayCurrent(ref _serotonin5Ht1Current, dtMs, 520.0);
		DecayCurrent(ref _serotonin5Ht2Current, dtMs, 260.0);
		DecayCurrent(ref _nicotinicCurrent, dtMs, 22.0);
		DecayCurrent(ref _muscarinicCurrent, dtMs, 650.0);
		DecayCurrent(ref _adrenergicAlphaCurrent, dtMs, 360.0);
		DecayCurrent(ref _adrenergicBetaCurrent, dtMs, 280.0);
	}

	private static void DecayCurrent(ref double current, double dtMs, double tauMs)
	{
		if (!double.IsFinite(current))
		{
			current = 0.0;
			return;
		}

		current *= Math.Exp(0.0 - dtMs / tauMs);
		if (Math.Abs(current) < 1E-06)
		{
			current = 0.0;
		}
	}

	private static NeuronModelKind ParseModel(string neuronModel)
	{
		if (string.Equals(neuronModel, "LIF", StringComparison.OrdinalIgnoreCase))
		{
			return NeuronModelKind.Lif;
		}
		if (string.Equals(neuronModel, "HH", StringComparison.OrdinalIgnoreCase))
		{
			return NeuronModelKind.Hh;
		}
		return NeuronModelKind.Izhikevich;
	}

	private void StabilizeDynamicState()
	{
		if (_hh is null && _olive is null) _v = FiniteClamp(_v, -120.0, 80.0, _subtype.RestingPotential);
		_u = FiniteClamp(_u, -120.0, 120.0, 0.2 * _v);
		_phase = double.IsFinite(_phase) ? _phase : (double)Index * 0.017;
		_ampaCurrent = FiniteClamp(_ampaCurrent, 0.0, 10000.0, 0.0);
		_nmdaCurrent = FiniteClamp(_nmdaCurrent, 0.0, 10000.0, 0.0);
		_gabaACurrent = FiniteClamp(_gabaACurrent, 0.0, 10000.0, 0.0);
		_gabaBCurrent = FiniteClamp(_gabaBCurrent, 0.0, 10000.0, 0.0);
		_metabotropicGlutamateCurrent = FiniteClamp(_metabotropicGlutamateCurrent, 0.0, 10000.0, 0.0);
		_dopamineD1Current = FiniteClamp(_dopamineD1Current, 0.0, 10000.0, 0.0);
		_dopamineD2Current = FiniteClamp(_dopamineD2Current, 0.0, 10000.0, 0.0);
		_serotonin5Ht1Current = FiniteClamp(_serotonin5Ht1Current, 0.0, 10000.0, 0.0);
		_serotonin5Ht2Current = FiniteClamp(_serotonin5Ht2Current, 0.0, 10000.0, 0.0);
		_nicotinicCurrent = FiniteClamp(_nicotinicCurrent, 0.0, 10000.0, 0.0);
		_muscarinicCurrent = FiniteClamp(_muscarinicCurrent, 0.0, 10000.0, 0.0);
		_adrenergicAlphaCurrent = FiniteClamp(_adrenergicAlphaCurrent, 0.0, 10000.0, 0.0);
		_adrenergicBetaCurrent = FiniteClamp(_adrenergicBetaCurrent, 0.0, 10000.0, 0.0);
		_aisVoltage = FiniteClamp(_aisVoltage, -90.0, 35.0, _subtype.RestingPotential);
		_basalDendriteVoltage = FiniteClamp(_basalDendriteVoltage, -85.0, -35.0, _subtype.RestingPotential - 3.0);
		_apicalDendriteVoltage = FiniteClamp(_apicalDendriteVoltage, -85.0, -35.0, _subtype.RestingPotential - 3.0);
		_calciumTrace = FiniteClamp(_calciumTrace, 0.0, 1.0, 0.0);
		_adaptationCurrent = FiniteClamp(_adaptationCurrent, 0.0, 50.0, 0.0);
		_relativeRefractoryScale = FiniteClamp(_relativeRefractoryScale, 0.0, 1.0, 0.0);
		_refractoryMs = FiniteClamp(_refractoryMs, 0.0, 1000.0, 0.0);
		_dendriticPlateauTrace = FiniteClamp(_dendriticPlateauTrace, 0.0, 1.0, 0.0);
		_proximalClusterTrace = FiniteClamp(_proximalClusterTrace, 0.0, 1.4, 0.0);
		_distalClusterTrace = FiniteClamp(_distalClusterTrace, 0.0, 1.4, 0.0);
		_plateauRecoveryMs = FiniteClamp(_plateauRecoveryMs, 0.0, 1000.0, 0.0);
		_homeostaticActivityTrace = FiniteClamp(_homeostaticActivityTrace, 0.0, 1.0, 0.0);
		_homeostaticExcitabilityBias = FiniteClamp(_homeostaticExcitabilityBias, -0.18, 0.22, 0.0);
		_homeostaticInhibitoryBias = FiniteClamp(_homeostaticInhibitoryBias, -0.15, 0.2, 0.0);
		_astrocyteGlutamateLoad = FiniteClamp(_astrocyteGlutamateLoad, 0.0, 1.0, 0.0);
		_astrocytePotassiumLoad = FiniteClamp(_astrocytePotassiumLoad, 0.0, 1.0, 0.0);
		_astrocyteLactateSupport = FiniteClamp(_astrocyteLactateSupport, 0.0, 1.0, 0.0);
		_striatalUpStateTrace = FiniteClamp(_striatalUpStateTrace, 0.0, 1.0, 0.0);
		_lastNetSynapticCurrent = FiniteClamp(_lastNetSynapticCurrent, -10000.0, 10000.0, 0.0);
		ActivityTrace = float.IsFinite(ActivityTrace) ? Math.Clamp(ActivityTrace, 0f, 1f) : 0f;
		FiringRateHz = float.IsFinite(FiringRateHz) ? Math.Max(0f, FiringRateHz) : 0f;
	}

	private static double FiniteClamp(double value, double minimum, double maximum, double fallback)
		=> double.IsFinite(value) ? Math.Clamp(value, minimum, maximum) : fallback;

	private static float FiniteFloat(double value, float fallback)
		=> double.IsFinite(value) && value >= -float.MaxValue && value <= float.MaxValue
			? (float)value
			: fallback;
}
