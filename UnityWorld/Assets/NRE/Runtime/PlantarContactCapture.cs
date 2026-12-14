using System;
using System.Collections.Generic;
using UnityEngine;

namespace Nre.UnityWorld
{
    // Opt-in for isolated tendon capture. Never hold Unity's reusable Collision
    // or use these observations to change a force, command or physics step.
    internal sealed class PlantarContactCapture
    {
        [Serializable] internal sealed class Point
        {
            public Vector3 position, normal, impulse, local;
            public float separation;
            public bool ownCollider;
            public string other;
        }
        [Serializable] internal sealed class Pair
        {
            public bool onset;
            public Vector3 impulse;
            public Point[] points;
        }
        [Serializable] internal sealed class Foot
        {
            public string site;
            public Pair[] pairs;
        }
        [Serializable] internal sealed class Endpoint
        {
            public string sessionId, stateHash, observationsHash;
            public long sequence, physicsStep;
            public Foot[] feet;
        }

        readonly string site;
        readonly BoxCollider box;
        readonly List<Pair> pairs = new List<Pair>();

        internal PlantarContactCapture(ArticulatedAvatar.Link link)
        {
            site = link.name;
            box = link.body.GetComponentInChildren<BoxCollider>();
            if (box == null || link.sensor.plantarCapture != null)
                throw new InvalidOperationException("Expected a fresh foot sensor and collider.");
            link.sensor.plantarCapture = this;
        }

        internal void Clear() => pairs.Clear();

        internal void Record(Collision collision, bool onset)
        {
            var points = new Point[collision.contactCount];
            for (int i = 0; i < points.Length; i++)
            {
                var cp = collision.GetContact(i);
                points[i] = new Point {
                    position = cp.point, normal = cp.normal, impulse = cp.impulse, separation = cp.separation,
                    ownCollider = cp.thisCollider == box, other = cp.otherCollider ? cp.otherCollider.name : ""
                };
            }
            pairs.Add(new Pair { onset = onset, impulse = collision.impulse, points = points });
        }

        internal Foot Snapshot()
        {
            // Use the same post-step foot frame as BodyFrame.FootPressure.
            foreach (var pair in pairs)
                foreach (var point in pair.points)
                    point.local = box.transform.InverseTransformPoint(point.position) - box.center;
            return new Foot { site = site, pairs = pairs.ToArray() };
        }
    }
}
