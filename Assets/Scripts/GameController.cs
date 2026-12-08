using System;
using UnityEngine;

namespace StarlightUnity
{
    public enum Section { City, Merge, Wardrobe, Runway, Social, Chat, Story, Maya }

    public sealed class GameController : MonoBehaviour
    {
        public GameState State { get; private set; }
        public Section Current { get; private set; }
        public StageWorld World { get; private set; }
        public AtelierWorld Atelier { get; private set; }
        public MayaGltfLoader Maya { get; private set; }
        public StarlightHUD Hud { get; private set; }
        public StoryCollection Story { get; private set; }
        public int SelectedCell { get; private set; } = -1;
        public int StoryLine { get; private set; }
        public int ChatCharacter { get; private set; }
        public int RunwayMarks { get; private set; }
        public int RunwaySum { get; private set; }
        public bool RunwayActive { get; private set; }
        public float RunwayPhase { get { return Mathf.Repeat(Time.time * 0.75f, 1f); } }
        public string Notice { get; private set; } = "Ateliê Aurora 3D • versão 0.3.2 • teste de compilação automática.";
        public static readonly string[] Places = { "Estúdio Lumière", "Ateliê Aurora", "Passarela Neon", "Café dos Artistas", "Noite de Estreia" };
        public static readonly string[] Outfits = { "Casual Urbano", "Noite de Gala", "Estilo Rebelde" };
        public static readonly string[] Names = { "Helena", "Rafael", "Bianca", "Augusto" };
        public static readonly string[] PortraitKeys = { "helena", "rafael", "bianca", "augusto" };

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        private static void Bootstrap()
        {
            if (FindFirstObjectByType<GameController>() == null)
                new GameObject("STARLIGHT | Unity Native").AddComponent<GameController>();
        }

        private void Awake()
        {
            Application.targetFrameRate = 60;
            Screen.sleepTimeout = SleepTimeout.NeverSleep;
            State = LocalSave.Load();
            State.costume = Mathf.Clamp(State.costume,0,Outfits.Length-1);
            var text = Resources.Load<TextAsset>("Data/episodes");
            Story = text != null ? JsonUtility.FromJson<StoryCollection>(text.text) : new StoryCollection { episodes = new StoryEpisode[0] };
            World = new GameObject("3D World - Native Unity").AddComponent<StageWorld>();
            World.transform.SetParent(transform);
            Maya = World.PerformerAnchor.gameObject.AddComponent<MayaGltfLoader>();
            Atelier = new GameObject("Atelier Aurora | 3D Dressing Room").AddComponent<AtelierWorld>();
            Atelier.transform.SetParent(transform);
            Atelier.transform.position = new Vector3(100f,0,0);
            Atelier.SetVisible(false);
            Hud = new GameObject("Starlight HUD").AddComponent<StarlightHUD>();
            Hud.transform.SetParent(transform);
            Hud.Initialize(this);
            Current = Section.City;
        }
        private void Start()
        {
            Debug.Log("[STARLIGHT 0.3.2] Primeiro teste de auto-build apos reautorizacao GitHub.");
            World.SetRoom(State.location);
            Navigate(Section.Wardrobe);
            Atelier.SelectLook(State.costume);
            Atelier.SetHairColor(State.hairstyle);
        }
        private void Update()
        {
            World.Animate(Time.deltaTime);
            if (Current == Section.Runway && RunwayActive) Hud.UpdateRunwayMeter(RunwayPhase);
            if (Current == Section.Wardrobe) Hud.UpdateAtelierStatus(Atelier.LookStatus);
        }
        private void OnApplicationPause(bool pause) { if (pause) Persist(); }
        private void OnApplicationQuit() { Persist(); }
        private void Persist() { LocalSave.Save(State); }
        private void Changed(string notice = null)
        {
            if (!string.IsNullOrEmpty(notice)) Notice = notice;
            Persist();
            Hud.Refresh();
        }
        public void Navigate(Section section)
        {
            Current = section;
            World.SetMode(section, State.location);
            Atelier.SetVisible(section == Section.Wardrobe);
            Maya.ShowMaya(section == Section.Maya);
            if (section == Section.Story) StoryLine = 0;
            if (section != Section.Merge) SelectedCell = -1;
            Hud.Refresh();
        }
        public void Travel(int place)
        {
            State.location = Mathf.Clamp(place, 0, Places.Length - 1);
            World.SetRoom(State.location);
            Changed("Destino: " + Places[State.location]);
        }
        public void SelectOutfit(int index)
        {
            State.costume = Mathf.Clamp(index, 0, Outfits.Length - 1);
            Atelier.SelectLook(State.costume);
            Changed("Look escolhido: " + Outfits[State.costume]);
        }
        public void ChangeHair()
        {
            State.hairstyle = (State.hairstyle + 1) % 4;
            Atelier.SetHairColor(State.hairstyle);
            Changed("Cor de cabelo: opção " + (State.hairstyle+1) + " de 4.");
        }
        public void ChangeMakeup()
        {
            State.makeup = (State.makeup + 1) % 4;
            Changed("Maquiagem atualizada no perfil.");
        }
        public void GeneratePiece()
        {
            if (State.energy <= 0) { Changed("A energia acabou."); return; }
            int empty = Array.FindIndex(State.board, v => v == 0);
            if (empty == -1) { Changed("Tabuleiro cheio: combine duas peças iguais."); return; }
            State.board[empty] = 1;
            State.energy--;
            Changed("Nova peça no tabuleiro.");
        }
        public void TapCell(int cell)
        {
            if (cell < 0 || cell >= State.board.Length) return;
            if (State.board[cell] <= 0)
            {
                SelectedCell = -1;
                Hud.Refresh();
                return;
            }
            if (SelectedCell < 0 || SelectedCell == cell)
            {
                SelectedCell = cell;
                Hud.Refresh();
                return;
            }
            int left = State.board[SelectedCell];
            int right = State.board[cell];
            if (left > 0 && left == right && right < 6)
            {
                State.board[cell] = right + 1;
                State.board[SelectedCell] = 0;
                SelectedCell = -1;
                Changed("Combinação! Peça de nível " + State.board[cell]);
            }
            else
            {
                SelectedCell = cell;
                Hud.Refresh();
            }
        }
        public void DeliverPiece()
        {
            int target = 3 + Mathf.Min(State.mergeDeliveries / 2, 2);
            int slot = Array.FindIndex(State.board, v => v >= target);
            if (slot < 0) { Changed("Crie uma peça de nível " + target + " para entregar."); return; }
            State.board[slot] = 0;
            State.mergeDeliveries++;
            State.coins += 40;
            State.stars += 2;
            State.energy = Mathf.Min(State.energy + 4, 100);
            Changed("Pedido entregue! +40 moedas, +2 estrelas.");
        }
        public void StartRunway()
        {
            RunwayMarks = 0;
            RunwaySum = 0;
            RunwayActive = true;
            Notice = "Toque em POSE quando o marcador estiver no centro.";
            Hud.Refresh();
        }
        public void TapRunway()
        {
            if (!RunwayActive) return;
            float diff = Mathf.Abs(RunwayPhase - 0.5f);
            int score = Mathf.RoundToInt(Mathf.Clamp(105f - diff * 230f, 15, 100));
            RunwaySum += score;
            RunwayMarks++;
            if (RunwayMarks == 5)
            {
                RunwayActive = false;
                int average = RunwaySum / 5;
                State.lastRunwayScore = Mathf.RoundToInt(average * .8f + (10 + State.costume * 3) * .2f);
                if (State.lastRunwayScore > State.runwayBest) State.runwayBest = State.lastRunwayScore;
                if (State.lastRunwayScore >= 65 && State.runwayAwards == 0)
                {
                    State.runwayAwards++;
                    State.coins += 75;
                    State.stars += 5;
                    State.fans += 40;
                }
                Changed("Passarela concluída! Pontuação: " + State.lastRunwayScore + "/100");
            }
            else Changed("Pose " + RunwayMarks + "/5: " + score + " pontos");
        }
        public void TakePhoto()
        {
            State.photosTaken++;
            Changed("Ensaio registrado com o look " + Outfits[State.costume] + ".");
        }
        public void Publish()
        {
            if (State.photosTaken <= State.posts) { Changed("Fotografe um novo look antes de publicar."); return; }
            State.posts++;
            int earned = Mathf.Clamp(20 + State.costume * 7 + State.lastRunwayScore / 4, 20, 65);
            State.fans += earned;
            Changed("Glamgram: novo post! +" + earned + " fãs.");
        }
        public void ChatWith(int index)
        {
            ChatCharacter = Mathf.Clamp(index, 0, 3);
            Hud.Refresh();
        }
        public void AnswerChat(bool supportive)
        {
            int changed = supportive ? 2 : 1;
            State.bonds[ChatCharacter] += changed;
            State.lastChat = Names[ChatCharacter] + (supportive ? ": Que bom poder contar com você, Lia!" : ": Vou pensar no que você disse.");
            Changed("Vínculo com " + Names[ChatCharacter] + " +" + changed);
        }
        public void NextStoryLine()
        {
            if (Story == null || Story.episodes == null || State.chapter >= Story.episodes.Length) return;
            StoryEpisode episode = Story.episodes[State.chapter];
            StoryLine = Mathf.Min(StoryLine + 1, episode.lines.Length);
            Hud.Refresh();
        }
        public void ChooseStory(int option)
        {
            if (Story == null || Story.episodes == null || State.chapter >= Story.episodes.Length) return;
            StoryEpisode ep = Story.episodes[State.chapter];
            if (option < 0 || option >= ep.choices.Length) return;
            State.storyChoices[State.chapter] = option;
            StoryChoice choice = ep.choices[option];
            if (choice.bonds != null)
                foreach (var b in choice.bonds)
                    for (int i = 0; i < Names.Length; i++)
                        if (string.Equals(b.who, PortraitKeys[i], StringComparison.OrdinalIgnoreCase)) State.bonds[i] += b.delta;
            State.chapter++;
            State.stars += 2;
            StoryLine = 0;
            Changed("Capítulo concluído: " + ep.title + " · +2 estrelas.");
        }
        public void RewardEnergy()
        {
            if (State.coins < 35) { Changed("Moedas insuficientes para energia."); return; }
            State.coins -= 35;
            State.energy = Mathf.Min(100, State.energy + 20);
            Changed("Energia recuperada.");
        }
    }
}
