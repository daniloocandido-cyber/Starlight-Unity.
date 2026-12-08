using System;
using System.IO;
using UnityEngine;

namespace StarlightUnity
{
    [Serializable]
    public sealed class GameState
    {
        public int schema = 1;
        public int coins = 220;
        public int stars = 22;
        public int energy = 60;
        public int fans = 150;
        public int costume = 0;
        public int hairstyle = 0;
        public int makeup = 0;
        public int location = 0;
        public int mergeDeliveries = 0;
        public int lastRunwayScore = 0;
        public int runwayBest = 0;
        public int runwayAwards = 0;
        public int photosTaken = 0;
        public int posts = 0;
        public int campaign = 0;
        public int chapter = 0;
        public int[] board = new int[42];
        public int[] bonds = new int[4];
        public int[] storyChoices = new int[12];
        public string lastChat = "";
        public GameState() { for (int i = 0; i < storyChoices.Length; i++) storyChoices[i] = -1; }
    }

    public static class LocalSave
    {
        private static string PathName { get { return Path.Combine(Application.persistentDataPath, "starlight_unity.json"); } }

        public static GameState Load()
        {
            try
            {
                if (!File.Exists(PathName)) return new GameState();
                GameState state = JsonUtility.FromJson<GameState>(File.ReadAllText(PathName));
                if (state == null || state.schema != 1 || state.board == null || state.board.Length != 42 ||
                    state.bonds == null || state.bonds.Length != 4 || state.storyChoices == null || state.storyChoices.Length != 12)
                    return new GameState();
                return state;
            }
            catch (Exception err)
            {
                Debug.LogWarning("Starlight: save could not be read: " + err.Message);
                return new GameState();
            }
        }
        public static void Save(GameState state)
        {
            try { File.WriteAllText(PathName, JsonUtility.ToJson(state, true)); }
            catch (Exception err) { Debug.LogWarning("Starlight save failed: " + err.Message); }
        }
    }

    [Serializable] public sealed class DialogueLine { public string who; public string text; }
    [Serializable] public sealed class BondEffect { public string who; public int delta; }
    [Serializable] public sealed class StoryChoice { public string text; public string note; public DialogueLine[] after; public BondEffect[] bonds; }
    [Serializable] public sealed class StoryEpisode { public string title; public string place; public string tag; public int cost; public DialogueLine[] lines; public StoryChoice[] choices; }
    [Serializable] public sealed class StoryCollection { public StoryEpisode[] episodes; }
}
