using System.Security.Cryptography;
using System.Text.Json;

namespace NRE.SimAvatar;

internal enum MuscleHipSide { Left,Right }
// All landmarks/hints are in their respective body's LOCAL material frame.
// Side labels and anatomical hints are declarations, not inferred from motion.
internal sealed record HipMaterialLandmarks(string PelvisId,string LeftFemurId,string RightFemurId,
    MusclePathVector LeftHipInPelvis,MusclePathVector RightHipInPelvis,
    MusclePathVector LeftHipInFemur,MusclePathVector LeftKneeInFemur,
    MusclePathVector RightHipInFemur,MusclePathVector RightKneeInFemur,
    MusclePathVector PelvisSuperiorHint,MusclePathVector FemurAnteriorHint,int Handedness);

// A reduced similarity map for fixed pelvis/femur paths. This neither changes
// native anatomy nor imports source muscle dynamics, wrapping or joint models.
internal sealed class AvatarHipMuscleFrameMap
{
    internal const string Version="paired-hip-material-similarity-v1";
    public AvatarMuscleFrameMap Pelvis {get;}
    public AvatarMuscleFrameMap LeftFemur {get;}
    public AvatarMuscleFrameMap RightFemur {get;}
    public string Fingerprint {get;}
    internal AvatarHipMuscleFrameMap(HipMaterialLandmarks source,HipMaterialLandmarks target,
        string sourceSha256,string targetGeometrySha256)
    {
        ArgumentNullException.ThrowIfNull(source);ArgumentNullException.ThrowIfNull(target);
        foreach(var model in new[]{source,target})
            if(new[]{model.PelvisId,model.LeftFemurId,model.RightFemurId}.Distinct(StringComparer.Ordinal).Count()!=3)
                throw new ArgumentException("Each pelvis and left/right femur must be a distinct body.");
        var sp=MuscleAnatomicalFrame.FromLeftRight(source.PelvisId,source.LeftHipInPelvis,source.RightHipInPelvis,source.PelvisSuperiorHint,source.Handedness);
        var tp=MuscleAnatomicalFrame.FromLeftRight(target.PelvisId,target.LeftHipInPelvis,target.RightHipInPelvis,target.PelvisSuperiorHint,target.Handedness);
        Pelvis=new(sp,tp,(target.RightHipInPelvis-target.LeftHipInPelvis).Magnitude/(source.RightHipInPelvis-source.LeftHipInPelvis).Magnitude,
            sourceSha256,targetGeometrySha256,"paired-left-right-hip-landmark-ratio");
        LeftFemur=Femur(source.LeftFemurId,target.LeftFemurId,source.LeftHipInFemur,source.LeftKneeInFemur,target.LeftHipInFemur,target.LeftKneeInFemur);
        RightFemur=Femur(source.RightFemurId,target.RightFemurId,source.RightHipInFemur,source.RightKneeInFemur,target.RightHipInFemur,target.RightKneeInFemur);
        Fingerprint=Convert.ToHexString(SHA256.HashData(JsonSerializer.SerializeToUtf8Bytes(new{Version,Source=source,Target=target,
            Pelvis=Pelvis.Fingerprint,Left=LeftFemur.Fingerprint,Right=RightFemur.Fingerprint})));
        AvatarMuscleFrameMap Femur(string sid,string tid,MusclePathVector hip,MusclePathVector knee,MusclePathVector thip,MusclePathVector tknee)=>
            new(MuscleAnatomicalFrame.FromProximalDistal(sid,hip,knee,source.FemurAnteriorHint,source.Handedness),
                MuscleAnatomicalFrame.FromProximalDistal(tid,thip,tknee,target.FemurAnteriorHint,target.Handedness),
                (thip-tknee).Magnitude/(hip-knee).Magnitude,sourceSha256,targetGeometrySha256,"paired-hip-knee-landmark-ratio");
    }
    internal AvatarMusclePath BindFixedHipPath(string muscleId,MuscleHipSide side,IReadOnlyList<MusclePathAnchor> original)
    {
        ArgumentNullException.ThrowIfNull(original);
        var femur=side switch{MuscleHipSide.Left=>LeftFemur,MuscleHipSide.Right=>RightFemur,_=>throw new ArgumentOutOfRangeException(nameof(side))};
        if(original.Count<2||original.Any(p=>p is null)||
            !original.Select(p=>p.BodyId).ToHashSet(StringComparer.Ordinal).SetEquals(new[]{Pelvis.Source.BodyId,femur.Source.BodyId}))
            throw new ArgumentException("Retain a fixed path attached to the pelvis and exactly the declared ipsilateral femur.");
        return new(muscleId,Pelvis.TargetGeometrySha256,Fingerprint,original.Select(p=>
            (p.BodyId==Pelvis.Source.BodyId?Pelvis:femur).BindPoint(p.AttachmentId,p.BodyId,p.LocalPositionMeters)).ToArray());
    }
}
