#nullable enable
using System.Text;
using System.Text.Json;
using NeuralResonanceEngine.Protocol;
using NRE.SimAvatar;

internal static class MerkelFibreStudy
{
    private sealed record Segment(int UntilMs, MerkelStressPa Stress);
    private sealed record Trial(string Name, PlantarSide Side, PlantarRegion Region, Segment[] Segments);

    internal static void Run(string fixtures, string output)
    {
        if (!Path.IsPathFullyQualified(fixtures) || !Path.IsPathFullyQualified(output) ||
            File.Exists(output) || Directory.Exists(output))
            throw new ArgumentException("Require a frozen stimulus file and new results directory.");
        var trials = JsonSerializer.Deserialize<Trial[]>(File.ReadAllText(fixtures),new JsonSerializerOptions
        {
            AllowDuplicateProperties = false, RespectRequiredConstructorParameters = true,
            UnmappedMemberHandling = System.Text.Json.Serialization.JsonUnmappedMemberHandling.Disallow
        })!;
        Guid session = StableNeuralIdentity.Create("prescribed-internal-stress", AvatarMerkelFibre.Version);
        Directory.CreateDirectory(output);
        foreach (var trial in trials)
        {
            if (trial.Name.Length == 0 || trial.Name.Any(c=>!char.IsAsciiLetterOrDigit(c) && c!='-') ||
                trial.Segments.Length == 0) throw new ArgumentException("Require named stress histories.");
            var field = new PlantarField(trial.Side,trial.Region);
            var cell = StableNeuralIdentity.Create("merkel-fixture",trial.Name,field.Side,field.Region);
            foreach(int perMs in new[]{1,4})
            {
                var fibre = new AvatarMerkelFibre(session,cell,field,1000,1d/perMs);
                var path = Path.Combine(output,trial.Name+"-"+perMs+".jsonl");
                using var writer = new StreamWriter(new FileStream(path, FileMode.CreateNew),
                    new UTF8Encoding(false,true));
                foreach(var segment in trial.Segments)
                {
                    long stop = checked(segment.UntilMs*perMs);
                    if(stop<=fibre.CompletedSteps)throw new ArgumentException("Nonincreasing stress schedule.");
                    while(fibre.CompletedSteps<stop)
                    {
                        long step=fibre.CompletedSteps;
                        var row=fibre.Advance(step,segment.Stress);
                        if(!ReferenceEquals(row,fibre.Advance(step,segment.Stress)))
                            throw new InvalidOperationException("Replayed sample changed the fibre.");
                        writer.WriteLine(JsonSerializer.Serialize(row));
                    }
                }
                Console.WriteLine($"{trial.Name} {perMs} steps/ms, {fibre.CompletedSteps} steps, {fibre.EventCount} events.");
            }
        }
    }
}
