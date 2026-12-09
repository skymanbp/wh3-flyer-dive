# Decisions

Rulings by the mod's owner, oldest first. A ruling is quoted in the owner's own words where one
was given. An entry marked *assessment* is the maintainer's answer to a question the owner
asked, not a ruling; it stands until the owner says otherwise.

Two parts:

* **E1–E8, before 2026-11-17.** Made while the mod was still built inside the Lore Disasters
  repository. Copied here word for word from that repository's ledger (in Chinese, as written),
  so this file is complete on its own. The old section numbers are kept in each heading because
  the code comments and `docs/HISTORY.md` still cite them.
* **D1 onward, from 2026-11-17.** Written here.

Old number → entry here: §C8-45 item 3 → E1, §C8-57 → E2, §C8-58 → E3, §C8-59 → E4, §C8-60 → E5,
§C8-61 → E6, §C8-78 → E7, §C8-88 → E8, §C8-112 → D1–D5. A citation of the form `§C11 <NAME>`
points at the section of that name in `docs/HISTORY.md`; "ARCHITECTURE「飞兽俯冲统一规格」" is
`docs/SPEC.md`.

## Before 2026-11-17 (imported)

### E1 · 空军俯冲冲锋：做换动作的完整版（原 §C8-45 第 3 条，2026-11-09 用户裁定）

> 原条目另有三条与飞行模组无关（兵模数量、军队容量、递增攻势），留在主模组的台账里，这里只收第 3 条。

空军俯冲冲锋：直接做换动作的完整版——逐个飞行骨架换上带前向位移的空对地冲锋动作（动画表 `FLY_CHARGE_AIR_TO_GROUND` 103 号、`FLY_CHARGE_LAND` 104 号槽位），配合 `battle_entities.flying_charge_speed` 等数据调整；做成本模组内容，并可另出独立小模组。调研报告 `research_1109/air_dive_charge.md`。承载步 ccm 125。

### E2 · 近战中起飞：引擎补丁给全体飞行单位（2026-11-12 用户裁定）（原 §C8-57）

> 编号说明：integrate-1113（2026-11-13）合并时改号，车道 `air-dive-takeoff-w1 / air-dive-mp-dive-w1` 原记 §C8-49；该车道的提交说明与冻结证据仍写旧号。

1. 用户原话（经协调者转达）：起飞补丁用于**全部飞行单位**（双方、含 AI）。
2. 做法：经 memreader Plus 的 `handle:patch` 在 `0x143053d05`（9.0.5）把交战判定后的条件跳转 `0f 84 80 00 00 00` 改为无条件跳转 `e9 81 00 00 00 90`：起飞前的 3.0 秒计时不再被交战判定一直按满，总是倒数。特征码须恰好命中一次、原字节相符才写，可撤回。单一源 `tools/lib/air_dive_rules.py`（TAKEOFF_*），主包与独立小模组 `ld_air_dive.pack` 同发（小模组以 memreader Plus 为声明前置）。
3. 联机：补丁改的是各端都执行的战斗模拟代码。战役里经 memreader 协商步骤，各端一致才装；战役外的联机战斗撤回；单机直接装。经过与实测见 §C11 AIR-DIVE-TAKEOFF-W1。
4. 2026-11-12 同日被 §C8-58 取代：这一版「计时一律倒数」的字节补丁不再发货，改为「过半模型挨打才按住」。

### E3 · 近战起飞改为「过半模型挨打才按住」并发货；飞兽加速度下限撤回（2026-11-12 用户裁定）（原 §C8-58）

> 编号说明：integrate-1113（2026-11-13）合并时改号，车道 `air-dive-takeoff-w1 / air-dive-mp-dive-w1` 原记 §C8-50；该车道的提交说明与冻结证据仍写旧号。

1. 用户裁定（经协调者转达）：飞行单位只有在**真的挨打**时才被按在近战里。多模型单位要**过半存活模型**在最近 1.5 秒（15 个战斗时刻）内被近战打中才按住；单模型单位（龙）看它那一个模型。这条规则发货，取代 §C8-57 的字节补丁（那一版挨着打也能在下令 3 秒后飞走，可以冲完就走、反复冲）。
2. 用户裁定：飞兽加速度下限 8 撤回，用原版加速度。
3. 做法：三个代码洞，经 memreader Plus 位点加载器安装——两个在近战命中结算处记「哪个飞行实体在哪个时刻挨了打」，一个在起飞计时处按「现存模型里过半在窗口内挨过打」回答。唯一源 `tools/pipelines/pin_cave_asm.py`，主包与独立小模组 `ld_air_dive.pack` 同发。只算近战武器命中；远程、爆炸、冲撞伤害不算。
4. 联机与 §C8-57 相同：战役里经 memreader 协商，各端一致才开；战役外的联机战斗一律关闭；单机直接开。经过、数字与未验证项见 §C11 AIR-DIVE-TAKEOFF-W1 九。

### E4 · 连贯俯冲定 K 方案；穿阵按飞兽自身动量待研究地面骑兵后再定（2026-11-12 用户裁定，经协调者转达）（原 §C8-59）

> 编号说明：integrate-1113（2026-11-13）合并时改号，车道 `air-dive-continuous-w1` 原记 §C8-51；该车道的提交说明与冻结证据仍写旧号。

1. 采用 §C11 AIR-DIVE-CONTINUOUS-W1 的 K 方案为设计：489 号冲阵动作从落地速度起步只减不加，飞兽减速度 30，去掉 W13 的体型加重。暂不发货：先补完缺的实机局（飞马骑士、狮鹫骑士的原版落地对照），并实测减速度 30 对飞兽平常移动（不冲锋时的停步与转向）的副作用；之后再接进 `air_dive_rules`（唯一源），小模组与主包同走这一处。
2. 穿阵：用户倾向按飞兽自身质量×速度定冲多远，但担心对重甲反大型精锐步兵（拒马的戟兵、大剑士、混沌勇士、铁锤卫士之类）或骑兵这种中型目标也一样冲散不对。故：(a) 先查原版地面骑兵冲锋的冲击与穿阵由什么决定（质量、速度、冲锋加成、目标质量、拒马/反大型、阵型、碰撞门槛、冲撞攻击），要数据与实机读数（骑士对民兵、对拒马长矛、对重步兵、对骑兵）；(b) 把按自身动量的方案做成测试包，量它对这几类目标的效果；(c) 引擎路线保留为正式选项：静态查清引擎在哪决定冲锋者继续走还是停下、能否做成看目标的规则，报告改动要做什么；这一步不写游戏内存。
3. 车道规矩：用户在玩任何别的游戏时不启动战锤（每次启动前查进程表，有 StarSavior.exe 等就等）。

### E5 · 飞兽俯冲收成一份规格：动作一次连贯、穿深看相对动量（2026-11-12 用户令，经协调者转达）（原 §C8-60）

> 编号说明：integrate-1113（2026-11-13）合并时改号，车道 `air-dive-continuous-w1` 原记 §C8-52；该车道的提交说明与冻结证据仍写旧号。

1. 动作：全部飞兽的移动与攻击动作重做成真的俯冲冲进敌阵；一并修原版起飞降落直上直下、飞在目标头顶不打的毛病。
2. 机制：冲多深、打多重按双方相对动量定，与原版地面骑兵一样（用户例：银盔质量 1000、速度 115 能冲过站定的 250 质量步兵；1300 质量、速度 100 的飞行怪物应冲过 100 质量步兵；飞马也应如此）。引擎路线是正式选项（网络防护风险、联机须同包已知），报告要做什么。
3. 交付顺序：(a) 现有全部飞兽改动逐条清点（做什么、证据、保留 / 改 / 撤及理由，明确答狮鹫骑士现有做法是否保留、喷吐与起飞要不要改）；(b) 统一规格写进 `docs/ARCHITECTURE.md` 一节（两根支柱、规则、谁管什么、数只在 `air_dive_rules`）并附步骤；(c) 继续原版骑兵实测与引擎研究（落地在哪结束冲锋、落地的飞兽能否接着按地面冲锋走、由原版规则判停）。
4. 暂不发货；K 仍是已采用未发货，到符合规格再发。车道规矩不变。

落地：规格与清点见 `docs/ARCHITECTURE.md`「飞兽俯冲统一规格（AIR-DIVE-SPEC）」，实测见 §C11 AIR-DIVE-CONTINUOUS-W1。

### E6 · 冲多深、打多重由碰撞算出，不按兵种事先定；不做隐藏被动（2026-11-12 用户裁定，经协调者转达）（原 §C8-61）

> 编号说明：integrate-1113（2026-11-13）合并时改号，车道 `air-dive-continuous-w1` 原记 §C8-53；该车道的提交说明与冻结证据仍写旧号。

1. 用户原话：「减速要不要只靠被冲部队来给，让飞行单位自然减速，而不是用减速动作（去掉速度清零、减速的动作）？…冲不冲穿交给质量和速度自然决定？冲击伤害也是？根据被冲的部队类型来决定有点舍本逐末了吧」；「应该由计算得出，而不是事先用兵种来决定。」
   落实：触地不清零速度、不放减速的动作，飞兽带着落地速度往前走，只被撞上的身体减速；穿深、穿不穿与冲击伤害由质量、速度与引擎自己的碰撞算法（含拒马质量倍数，那也是算出来的）得出。不写按兵种的深度目标，不按兵种设深度上限。这就是引擎路线：用运行时探针找到触地清零速度的那一处与强加冲阵 / 减速的那一处，绕开它们，其余交给原版碰撞。数据层的 R、M 两条不再做。
2. D 档（冲锋时自动开的隐藏被动）不发。用户原话：「我们不做隐藏被动」——通则：不做隐藏被动。
3. 协调者告诉用户：用户测到的冲锋没有改引擎（数据 + 动作；只有起飞是引擎补丁）。本车道核对属实：冲阵、冲撞攻击都是数据与动作，读数器只读内存；起飞补丁在起飞车道。
4. 车道规矩不变：GAME_LOCK；用户在玩任何游戏（StarSavior、Overwatch 等）时不启动战锤；memreader Plus 位点 + 联机协商照起飞补丁；不跑 pytest、不建包。若引擎工作被安全防护拦下，停下报告，不绕。

落地：`docs/ARCHITECTURE.md`「飞兽俯冲统一规格（AIR-DIVE-SPEC）」按本条改写；原版骑兵停下的原因（碰撞还是接战锁定）与探针结果见 §C11 AIR-DIVE-CONTINUOUS-W1。

### E7 · 单体飞兽挨打窗口放宽到 3 秒（2026-11-16 用户裁定）（原 §C8-78）

> 接 §C11 FLYER-TAKEOFF-HITS：记录洞补全后，单体飞兽面对巨人、领主仍会在两次出手之间飞走——这些单位几秒才出手一次，长过 §C8-58 的 1.5 秒窗口。

改 §C8-58 的规则本身：一个飞行单位**只剩一个存活模型**时，那个模型最近 **3 秒**（30 个战斗时刻）内被近战打中就按住；两个及以上存活模型的单位仍是「过半存活模型 1.5 秒内挨打」。「存活」按引擎自己的现存飞行实体表数（模型死亡即离表），所以多模型单位死到只剩一个模型时也按 3 秒。其余不变：只算近战（引擎伤害类型 0），全体飞行单位、双方含 AI，联机走同一条协商。

### E8 · 飞行模组独立开发，主模组与它解耦（2026-11-17 用户裁定）（原 §C8-88）

用户原话：「同步到独立出去的开发目录，以后这个飞行mod在那边开发，主mod解耦飞行mod（以后主mod不包含飞行mod的更改）。GitHub那边也记得建仓库推送。」

1. **飞兽俯冲 / 起飞模组（创意工坊 3840651516，`ld_air_dive.pack`）只在独立仓库开发**：`D:/Projects/wh3-flyer-dive`，GitHub `skymanbp/wh3-flyer-dive`。主仓库不再存它的文件，也不再与它双向同步。
2. **主包 `ld_mod.pack` 不含飞行模组的任何改动**：俯冲与近战起飞的脚本与代码洞位点表、改名飞行动作表、对原版 / 自建 / 捐赠方飞兽实体与坐骑的俯冲改写（冲锋速度、减速度、冲锋距离、转向动作、跳击、质量下调、冲撞攻击与冲锋被动）、喷吐技能接战可放的整表替换，全部退出主包。
3. **取代**用户令 `minimods-in-main-1113`（「主包必须包含全部小模组」）中飞行模组那一半；引擎抗性等其余小模组仍按该令与主包同源。
4. **判别规矩**（本批定）：某行改动只为俯冲模组而存在（速度、质量、动作表重指）→ 出主包；属于该单位自己的设计（例如月盘骑士身体 `ld_moncav_tze_disc` 的 large 体型与质量下限、加尔劳赫去马鞍的身体）→ 留主包。逐行处置见 §C11 FLYER-DECOUPLE。
5. **共用件留主包**：`lib/ld_cave_common.lua`（只剩引擎抗性战斗入口用的记录行）、memreader Plus、动作编解码库、DB 写入器与 schema、`entity_read` 读取器；测试驱动共用件改放 `tools/pipelines/battle_autotest_harness.py`（那是主模组仓库的文件；本仓库的驱动是 `air_dive_autotest.py`，只由 `flyer_run.py` 调用）。
6. 落地：2026-11-17，车道 flyer-decouple（§C11 FLYER-DECOUPLE，墓碑 §C10.7）。

## 2026-11-17

Research behind D1–D5: `docs/research/2026-11-17-next-version-design.md`.

### D1 · Balance changes move to an optional submod

> 「这次把submod也做了，把接战中吐息和质量调整之类的平衡调整挪出来，单独作为一个submod发布。」
> Asked what exactly moves: 「只挪吐息和质量」.

- The main pack keeps the dive, the take-off rule, the per-flyer charge speeds and the
  collision attack.
- Two things leave it for the submod `flyer_dive_balance.pack`: breath attacks usable while
  engaged in melee, and the mass cut for large (×0.85) and very large (×0.75) flyers, with its
  exceptions (the celestial-lion override, the machine bodies left untouched).
- The submod requires the main mod. Both packs come out of one build run so they cannot disagree.

### D2 · Workshop pages carry one language per page version

> 「steam创意工坊是可以分开做中文/英文（不同语言）版本的。不用在同一个页面做两个版本。」

Each Workshop item gets a separate title and description per language (English, Simplified
Chinese). The texts are kept in `workshop/<item>/<language>/`.

### D3 · Take-off from melee: per model, by body size

> 「对于起飞，我们可以按照体型进行分档，不同体型起飞所需的"未被击中"时间改成不同的。」
> On the direction: 「越小等越久」. On multi-model units: 「按照单个兵模来算，这个兵模xx秒内被攻击击中就不能起飞。具体时间看上一条」.

One rule replaces the two earlier ones ("more than half of the living models struck within
1.5 s", and "the last living model struck within 3.0 s"):

**A flying model that was hit by a melee attack within the last N seconds cannot take off.**

| body size | N |
|---|---|
| very large | 3.0 s |
| large | 3.5 s |
| medium | 4.0 s |
| small | 4.5 s |

- Decided for each model on its own: in a unit of many models, the ones struck recently stay
  down and the others may lift off.
- Unchanged: only melee hits count; every flying unit, both sides, AI included; multiplayer
  through the same agreement. A ridden unit uses its mount's body size.
- Why this direction: the game's own data makes small bodies the easiest to interrupt
  (median chance to ignore a hit reaction: small 0 %, medium 25 %, large 50 %, very large 70 %),
  and no size becomes easier to pull out than it is today (3.0 s).
- Why per model: in the recorded fights a 24-model unit was never held under the old rule at any
  window up to 6 s, because at most 17–45 % of its models were struck at once.

### D4 · A dive into braced spears hurts the flyer, and does not stop it

> 「趁着这次更新，把这个impact damage to flyers也做了吧。」 Asked which form: 「照冲，但受伤」.

- A flyer that dives head-on into braced infantry carrying the game's `charge_reflection`
  attribute (136 units, spears and halberds for the most part) takes one reflection hit.
- **The hit is twice the game's own reflection damage** (owner, later the same night:
  「提高飞行部队受伤数值，让冲锋反制对飞行单位的威胁提高。可以直接翻倍伤害。」). The factor 2 is the
  mod's one number here; everything under it (the braced soldier's weapon, the game's
  `charge_reflect_*` and `impact_reflection_*` values) stays the game's.
- Scope of the doubling: the reflection hit this rule gives a diving flyer. A flyer's ordinary
  charge along the ground is left to the game unless the measurement shows both go through one
  engine path, in which case the owner is told before it ships.
- Whether the dive is stopped stays decided by mass and speed, as before. The vanilla bounce
  (the charger thrown back) is not brought back.
- No native mechanic does exactly this. Order of work: measure first (a ground-cavalry positive
  control and the flyer lanes), then choose the mechanism from the measurement. If it cannot be
  done without the bounce, the question goes back to the owner.
- **Measured offline on 2026-11-18 (`docs/HISTORY.md` PROBES-1118; nothing run in game yet):** the
  installed game has 129 land units with `charge_reflection`, not 136. The game itself already hurts
  the charger, two ways: a braced `charge_reflection` soldier's ordinary attacks on a charger whose
  charge factor is 0.7 or more are multiplied by `charge_reflect_damage_multiplier` (2), and a separate
  impact reflection applies its own damage. So this rule may need no damage source of its own. What
  "twice the game's own" means under that mechanism is asked of the owner after the control run.
- **Measured in game on 2026-11-18 (`docs/HISTORY.md` INGAME-1118 series 4, part 3):** the multiplier is
  what the game applies. Knights charging braced spearmen: applied 151 times, always 2.0, always to the
  braced soldier's hit on the charger, never the other way. Flyers diving into braced spearmen: applied 58
  times at 2.0 to hits on the flyers, so a dive and a ground charge go through one engine path. It barely
  hurts a large flyer: health lost in the 5 seconds after first contact was 0 for the star dragon and the
  manticore, 0.4% for the griffon knights and 3.0% for the pegasus knights. **Nothing of D4 is built yet.**
  Two questions go to the owner before it is: what factor the flyers get on top of the game's 2, and whether
  it covers a dive only or any charge by a flying unit.

### D5 · Second carry-through: no change (assessment, not a ruling)

> 「落地之后，飞行单位能否再次把步兵撞飞/撞穿应该也只看质量和速度……之前我们是怎么改的？应不应该是我说的这样？我也不确定，你需要研究和评估」

The answer below was given to the owner on 2026-11-17; he raised no objection.

- Fix in `80953c6`: the dive's special handling ends at the first melee engage (a body already
  in melee is never carried; any engage closes the slide window; an air re-charge ordered while
  engaged keeps it closed).
- After that fix a second charge from the ground is the game's own charge: mass, speed and
  bracing decide it. That is the behaviour the owner described.
- A speed threshold cannot replace those rules: for 15 flyers the dive's arrival speed and the
  ground charge speed differ by 2 m/s or less (burning chariot 0.7, the Tzeentch discs 1.2), and
  a threshold would also cut the slow end of every first dive.
- Not added: a "carried only within a few seconds of touchdown" bound. No remaining fault was
  measured after the fix, and it would change the multiplayer agreement for nothing.

### D6 · This repository is the mod's only home: rules, records and memory live here

> 「创意工坊、mod相关内容等等的更新、新的上传规则，还有一些决定啥的，全部同步更新到飞行mod开发目录，以后飞行mod的修改我就在那边进行了，你把相关规则和记忆搬过去，同时让那边跟这里解耦。」
> The same night, on a misreading: 「飞行仓库不是已经有了吗？本地和GitHub都有啊？……我的意思是把新的规则、记忆、更新，等等，搬过去，不是新建啊」

- Nothing new is created: everything moves **into** this existing repository (local
  `D:/Projects/wh3-flyer-dive`, GitHub `skymanbp/wh3-flyer-dive`).
- Moved here: the working rules (`CLAUDE.md`), every earlier ruling (E1–E8 above), the batch
  records (`docs/HISTORY.md`), the dive specification (`docs/SPEC.md`), the Workshop procedure
  and rules (`docs/WORKSHOP.md`), the state of the work in flight (`docs/STATUS.md`), and the
  assistant's project memory and plan for this directory.
- Decoupled: building, re-deriving the staged tables and running the tests need only this
  repository and the installed game. The retired two-way sync with the Lore Disasters repository
  is deleted. The Lore Disasters ledger keeps one-line pointers to here.
- The main mod's own flying bodies and donor flyers get the dive through a separate adapter pack
  later (owner, the same evening: personal mods are decoupled 「并做对主mod的适配」; the adapter
  waits for the main mod's rename, because every key it would name changes then). Until then the
  data for it is kept in this repository as a recorded snapshot and the shipped packs do not
  contain it.
- Pushing to GitHub, uploading to the Workshop, editing a Workshop page and creating a new
  Workshop item each need the owner's go-ahead in the conversation, every time.

### D7 · The flyer mod's working data moves to this side, with a record here

> 「飞行mod相关的数据全部搬过去。记得在那边仓库补上记录」 (owner, 2026-11-17 night, when asked what to
> do with the scratch folders; in the same answer he chose to delete the scratch older than
> 2026-11-16, 16.9 GB, and to keep the unpacked donor mods.)

- The scratch folders of the flyer work (test runs, probe output, builds, upload staging) move
  from the Lore Disasters scratch area to `D:/Projects/.worktrees/wh3-flyer-dive/`.
- What moved, from where and how large is recorded in `docs/HISTORY.md` (section DATA-MOVE-1117).

### D8 · Push the main branch only; the next version's branches stay local

> 问：「现在推上去吗？」答：「只推主分支」 (owner, 2026-11-17 night)

- `main` (the published code plus the rules and records that moved in) is pushed to GitHub.
- `update-1117` and `rider-seat-1117` stay local until the owed in-game checks are done; pushing them is
  asked again then.
- The go-ahead covers this one push. Later pushes are asked each time (D6).

## 2026-11-18

### D9 · The next version drops `ld` from every name the mod ships

> 问：「飞行模组的包现在叫 ld_air_dive.pack，名字里带 ld。新版要不要顺手改掉包名？」答：「这一版就改」
> (owner, 2026-11-18, while the mod was four days old on the Workshop)

- Covers every name the mod ships or writes: the main pack's file name, the script paths and file names
  inside it, the DB fragment names, the keys the mod mints (renamed flight tables, rider tables, the
  levelled clip, the cloned melee weapons, the two locomotion rows), the memreader Plus owners, the cave
  buffers' marks, the log files written next to `Warhammer3.exe`, the agreement titles shown in
  multiplayer, and the comments inside the shipped scripts. Also the development environment variables
  `LD_*` and the test probes' names. The old → new table is in `docs/HISTORY.md` RENAME-1118.
- New names carry no `ld`, `LD` or "lore disaster". The main pack becomes `flyer_dive_takeoff.pack`: it
  still sorts after `flyer_dive_balance.pack`, so the submod keeps winning the rows both ship (D1).
- Not renamed: keys of the base game; keys and names of the Lore Disasters mod kept as adapter input
  (`mod/tools/data/main_mod_flyers.json`, the adapter rows of `air_dive_rules.py`); the external test-only
  reader `ld_entity_read`; vendored memreader Plus; the historical records (E1–E8 above,
  `docs/HISTORY.md`, `docs/research/`, `mod/tools/evidence/`).
- **Subscribers may have to tick the mod again once** after the update (the launcher remembers the pack by
  its file name). This goes into the release's change notes, together with: an old copy of
  `ld_air_dive.pack` left in the game's `data` folder must be deleted, or both versions load.
- Old and new versions do not pair in a multiplayer campaign (the memreader Plus owners changed); the
  change notes say so, as they do whenever the agreement changes.

### D10 · The balance submod is withdrawn; breath while engaged becomes an MCT switch

> 「飞行模组之前说要再做一个平衡性submod，我想了下，撤回，吐息和质量改动依旧是放在同一个飞行mod里，但是开不开接战中吐息可以用mct去调整」
> (owner, 2026-11-18)

- D1 is withdrawn. The mod ships **one pack**, `flyer_dive_takeoff.pack`. Breath attacks usable while
  engaged in melee, and the mass cut for large (×0.85) and very large (×0.75) flyers with its exceptions,
  go back into it. There is no `flyer_dive_balance.pack` and no second Workshop item.
- Whether breath can be used while engaged in melee is a setting in the Mod Configuration Tool (MCT).
  The mass cut is not a setting.
- Maintainer's choices under this ruling (they stand until the owner says otherwise): the setting
  defaults to **on**, which is what the published version does; a player without MCT gets the default;
  MCT is optional, not a requirement.
- How the switch works is not chosen yet. The published version unlocks breath by leaving rows out of
  a DB table, and a setting cannot change a DB table while the game runs. The mechanism is picked from
  a measurement (offline first, then in game). If none holds up, the question goes back to the owner.
- What follows from it: D9's reason for the pack name (it had to sort after the submod) no longer
  applies, and the name `flyer_dive_takeoff.pack` stays, because the branch, its in-game records and
  the rename table already use it. D2's Workshop texts lose the submod item.
- **Mechanism chosen (maintainer, 2026-11-18, from the offline work; the in-game check is owed):** the
  shipped table stays unlocked. That is the on state: it needs no script, no MCT and no memreader Plus,
  and it is what the published version does. When the setting is off, a battle script puts the game's
  two locks back by hand: every 100 ms of battle time, each of the 20 breath abilities a unit owns is
  disabled while the unit is in melee (and, for the 12 abilities whose `grounded` row was dropped, while
  it is not flying), and enabled again when no lock holds. Not chosen: changing the engine's own check
  with a code cave, which would tie a cosmetic-sized setting to memreader Plus and to the multiplayer
  agreement.
- **A multiplayer battle ignores the setting and stays on** (maintainer's call until the owner says
  otherwise): the two players' settings can differ, and a script disabling abilities has never been
  seen in a multiplayer battle. Changing this needs a two-player test.
  **Replaced by D14 (owner, 2026-11-18):** a multiplayer campaign battle follows the setting; only a
  multiplayer battle outside a campaign still stays on.
- The settings page is English, or Simplified Chinese when the client is Simplified Chinese (told by
  the game's own word for the breath ability type). One language per string.
- **Checked in game on 2026-11-18 (`docs/HISTORY.md` INGAME-1118 series 4, part 4):** without MCT the
  switch is on and a breath order given in melee is accepted; with a stand-in settings pack saying off the
  script locks the 20 abilities and the engine refuses the order; saying on, it is accepted again. With the
  damage recorder: on, the enemy took 51 hits (1,949 damage) from a source that appears only after the
  breath order; off, none. Still owed: one look with the real MCT (settings page, reading order). A
  multiplayer battle was not run.

### D11 · The next version is uploaded only when the braced-spear damage is in and the take-off gap is explained

> Asked how the next version should be uploaded: 「等「撞长矛受伤」做完一起传」
> Asked about the one-or-two-tick gap in the take-off rule: 「查清再发」 (owner, 2026-11-18)

- No upload of the next version until all of these are built and checked in game: D4 (a dive into
  braced spears hurts the flyer), D10 (one pack, the MCT switch), and the gap recorded in
  `docs/STATUS.md` (a flyer whose countdown had long run out is hit once, ordered away on the next
  tick and airborne one tick later). The gap must be explained by a measurement, and fixed if it is
  the mod's.
- This replaces the maintainer's earlier call that the gap need not hold the release.
- The upload itself is still asked when everything is ready.
- **The gap is explained and fixed (2026-11-18, `docs/HISTORY.md` INGAME-1118 series 4, parts 1 and 2).**
  Measured: every model gets one flight update per tick; the update asks the take-off rule in phase 1 and in
  phase 2 while the countdown is above 0, and never in phase 2 at countdown 0 (0 of 18); hits are recorded
  after that tick's update. So a model hit at countdown 0 and ordered away before its next update was lifted
  unasked. Fix: when the mod records a melee hit on a model whose countdown is 0 in phase 1 or 2, it raises
  the countdown to 1, so the next update asks the rule. Checked in game: 2 such hits, both raised, both then
  asked and held; 8 take-offs, none early. The exact ordering (hit, then the order in the same tick) did not
  occur in that run; for it the proof is the emulator cases plus the measured engine behaviour.
- Of the three conditions above, D10 and the gap are met. **D4 is not built**, so nothing is uploaded yet.

### D12 · No compatibility patch for other mods' ridden units for now

> Asked whether to make a patch for the six ridden units of two subscribed mods: 「先不做」 (owner, 2026-11-18)

- The six units (the sword-and-shield pegasus knights of `lbm`, five ridden vampire units of
  `kaylika_auri_lahmians`) are left as they are. Their riders may come off the mount in a dive; that
  was never looked at in game. The note stays in `docs/STATUS.md`.

### D13 · Branch `rename-1118` is pushed

> Asked which repositories to push: 「飞行模组分支推公开仓库」 (owner, 2026-11-18)

- `rename-1118` (at `0a3b2c4`) is on GitHub as a branch. `main` is unchanged and still the published
  version. For this branch it replaces D8's "stay local until the in-game checks are done".
- The go-ahead covered that one push. Commits made after it stay local until asked again.

### D14 · In multiplayer the breath setting follows the host

> 「多人模式的MCT设置是根据主机（房主）的设置走的，不会不同步，你正常做就行。」 (owner, 2026-11-18)

- This replaces D10's "a multiplayer battle ignores the setting and stays on". A multiplayer **campaign**
  battle reads the setting exactly like a single-player battle.
- Checked in MCT's own scripts (Workshop 2927955021, `groovy_mct.pack`, read on 2026-11-18): in a
  multiplayer campaign the host's settings are sent to every machine (`systems/sync/main.lua`:
  `MctMpInitialLoad` on the first load, `MctMpFinalized` whenever the host finalizes; each machine applies
  them with `set_finalized_setting`), and the other players' options are locked
  (`objects/options/obj.lua`, lock reason `mct_lock_reason_mp_client`). A campaign battle reads that
  campaign's saved settings (`systems/registry/main.lua`, `load_campaign_battle`).
- **Maintainer's call, told to the owner:** a multiplayer battle **outside** a campaign (custom, quick,
  ranked) still stays on. MCT shares nothing there: each machine reads its own global settings
  (`systems/registry/main.lua`, context `battle`); the sync code is campaign-only and its messages go
  through `CampaignUI.TriggerCampaignScriptEvent`. Two players with different settings would have the
  script lock abilities on one machine only. The battle script tells the two kinds apart with
  `bm:is_from_campaign()`, the call the take-off and dive scripts already use
  (`lib/cave_common.lua`, `start_battle`); if that call fails in a multiplayer battle, the battle counts
  as outside a campaign and stays on.
- Wording follows the client. The Chinese settings page says 多人战役 / 多人战斗 / 主机
  (`local_cn.pack`: 13 / 18 / 19 uses; 联机 2, 房主 0).
- Not verified: no two-player battle was run. What MCT does is read from its code, not seen in a
  multiplayer session.

### D15 · Braced-spear damage: the maintainer sets the size, a dive only

> Asked how much a dive into braced spears should hurt (D4): 「冲锋反制的伤害我不确定是怎么计算的。你给它加到确实能造成一些伤害，但是不会太超标的程度。这个伤害应该只能由有冲锋反制技能的部队在站定的条件下才能触发吧？」
> Asked whether it covers a dive only or any charge by a flying unit: 「只算俯冲（推荐）」 (owner, 2026-11-18)

- **Size:** the owner leaves the number to the maintainer, inside two bounds: it must really cost the
  flyer health, and it must not be excessive. The number is chosen from an in-game measurement and is
  reported to the owner, with the measured losses, before the version is uploaded. This replaces D4's
  "twice the game's own" as the rule for the size.
- **Scope:** a dive from the air only. A flying unit's charge along the ground after it has landed stays
  the game's. If a dive cannot be told apart from a ground charge at the point where the damage is
  computed, the owner is told before it ships.
- **The owner's question, answered** from the installed game's data and the series 4 measurement
  (`docs/HISTORY.md` PROBES-1118 part two, INGAME-1118 series 4 part three): yes. The game multiplies only
  hits made by a unit that has the `charge_reflection` attribute (129 land units) while that unit is
  bracing (game text: "When bracing, this unit causes additional damage when attacking charging enemies";
  rule values `unit_braced_status_threshold` 0.75, `bracing_attack_angle` 80), and only when the charger's
  charge factor is at least 0.7. In game it was seen in one direction only, the braced soldier's hit on
  the charger: 151 times against knights, 58 times against flyers. The mod keeps those conditions and
  changes only how much such a hit costs a diving flyer.
- **Direction of the mechanism (maintainer, 2026-11-18, from the series 4 records; `docs/HISTORY.md`
  D15-ANALYSIS-1118):** a larger multiplier alone is ruled out. In the recorded flyer battle the three
  larger flyers lost no health at all in the seconds they dived through the braced line (their first loss
  came 5 to 12 seconds after landing, in the melee that followed), and by arithmetic on the recorded hits a
  multiplier of 8 would cost the star dragon about 3% in five seconds and the manticore about 35%. So the
  cost is taken once per model per dive, at the dive's contact with a bracing `charge_reflection` soldier,
  as a share of the model's own maximum health; the game's own doubling stays as it is. How it is done and
  the share are fixed after an offline build and an in-game measurement.
- **The offline design stopped before building (2026-11-18, `docs/HISTORY.md` D15-DESIGN-1118):** the
  damage calculator's test cannot be the trigger, because at the dive contact of the star dragon and of the
  manticore the game's conditions did not hold. The contact is recognised by what does happen there: the
  flyer's own impact and collision damage on a bracing soldier. No way of originating the hit on the flyer
  could be shown safe offline. Three ways exist: calling the engine's damage routine from a hook, writing the
  model's health directly, or adding the cost to the model's next melee hit. The first two are tried in
  test-only packs, one run each, after a probe run, while a ready-made engine or battle-script way of
  damaging a unit is looked for. The third turns "at the contact" into "paid on the next hit" and is not
  used without the owner's word.
- **A ready-made way to take health was found (2026-11-18, `docs/HISTORY.md` D15-PROBE-1118):** the game's
  battle scripts have `unit:reduce_hitpoints_unary(proportion, hide_bodies)`, and CA's own scripts use it.
  The maintainer tries this first: the hook only recognises the dive contact and records it, and the mod's
  battle script takes the share off through the game's own command. It acts on a whole unit, so for a unit
  of several models the share is scaled by the number of models that pay. Second choice: the damage
  routine's own branch that hits the attacker back. Both stay in test-only packs until measured in game.
- Not verified: whether 80 is the whole front arc or half of it. Of D15 only the test-only probe is built
  (offline); the rule itself is not.
- **Built into the shipped pack, offline (2026-11-18 night, `docs/HISTORY.md` D15-SHIP-1118).** The share is
  3% of the model's own maximum health for every body size (a test value, not the final number). One
  condition was added by the maintainer and is not the owner's wording: the flyer must be inside the game's
  own bracing angle (80) of the soldier's facing (`DIVE_COST_FRONT_ARC`, one switch); the game's own
  doubling does not test that angle. Nothing of it has run in game yet, and every in-game number of
  2026-11-18 was taken on the old sloped map (`docs/HISTORY.md` TEST-STD-1118), so the losses are measured
  again under the standard setup and reported to the owner before any upload.
- **The owner accepted 3% for every body size (2026-11-19).** The losses measured under the standard setup
  (`docs/HISTORY.md` D15-STD-1119: star dragon 282 of 9,424 and manticore 153 of 5,103, each 3.0%; griffon
  knights 1.5% and pegasus knights 0.8% of the whole unit; nothing against swordsmen) were reported, and the
  owner was asked: 「飞行模组：飞兽俯冲撞上正面架矛的步兵时，每个撞上的飞兽模型扣自己血量上限的 3%（实测星龙一次扣
  282 / 9,424；撞剑士这类不架矛的不扣）。四种体型都用 3%，可以吗？」 Answer: 「就用 3%」. So 3% is the number
  that ships, no longer a test value. The front-arc condition was named in the question (「正面架矛」) and
  stays. Still owed before the upload: the shipped pack itself (the one without the recorder) once in the
  game, and the refusal outside the front arc, which has not been seen in game.

### D16 · Branch `rename-1118` is pushed again

> Asked which commits to push: 「飞行模组分支推公开仓库」 (owner, 2026-11-18)

- `rename-1118` is on GitHub at `76e1228` (pushed `0a3b2c4..76e1228`: the rulings D10–D13, the one pack
  with the breath switch, the take-off gap fix, D14). `main` is unchanged and still the published version.
- As before, the go-ahead covered that one push. Commits made after it stay local until asked again.

### D17 · The local commits are pushed (2026-11-19)

> Asked whether to push the commits that were only local, in the main mod's repository, here and in the
> toughness mod's repository: 「三个仓库都推」 (owner, 2026-11-19)

- Here that is branch `rename-1118`: everything after `76e1228`, up to and including the commit that records
  this entry (D15 from the first analysis to the shipped pack, the one test standard and runner, the three
  standard battles). `main` is unchanged and still the published version.
- As before, the go-ahead covered that one push. Commits made after it stay local until asked again.

### D18 · In-game runs go alongside the main mod's offline background work (2026-11-19)

> Told that the in-game checks owed before the upload were waiting for a two-hour offline comparison of the
> main mod to finish: 「你直接开游戏就行。同时跑，加快开发进度」 (owner, 2026-11-19 afternoon)

- The in-game runs of this mod are started while that offline job of the main mod is still running. This is
  the owner's exception to "one heavy job at a time" for this pairing (a game run here, an offline
  comparison there). The runner's own refusals stay as they are (the owner's game, another game, the
  heavy-job lock, a test or build job), and it still never touches a game it did not start.
- Maintainer's reading, not the owner's words: the exception is about not waiting for the main mod's offline
  job. It does not cover two game runs at once, and it is not an approval to upload: the upload is asked
  separately, with the pack's size and checksum, the update note and the page text (`docs/WORKSHOP.md`).
- Checked before the first run: no game was running; 6.6 GB of 31 GB memory was available, so a run that
  dies for lack of memory is read as that, not as a defect of the mod.

### D19 · The text is shown to the owner before it is published (2026-11-19)

> 「文字描述发之前先给我看」 (owner, 2026-11-19 afternoon, while the in-game checks of D18 were being
> written up and the page text was being finished)

- Before an upload or a page change, the whole text that would be published is put in front of the owner in
  the conversation: title and description of each language, and the update note. Nothing is published until
  the owner has answered. This is the standing rule of `docs/WORKSHOP.md` and D6, said again for this
  version.
- Maintainer's reading, not the owner's words: 「文字描述」 covers the page descriptions and the update note
  alike, and a later change to a text that was already shown is shown again.

### D20 · The page keeps the live text; only the changes the owner passed, one by one (2026-11-19)

> Shown the rewritten per-language drafts and how they differ from the live page: 「能不能就和之前的一样？或者需要改/增/删
> 的内容一条条给我过？askuser给我？」 Then, item by item (eight questions, owner, 2026-11-19 afternoon):
>
> - the take-off line (the rule changed, the live sentence is wrong): 「不写秒数」
> - the new dive cost: 「直接在这条下面新加一条“增加冲锋反制造伤，增加长戟部队对飞行大型部队的威胁”」
> - the breath setting: one sentence after the breath line
> - the multiplayer sentence: 「保持原句」
> - one bilingual page or two: 「拆成中英两页」 (D2 stands)
> - the title: 「保持原标题」
> - the Chinese words 喷吐 / 接战 / 联机: the game client's 吹息 / 陷入近战 / 多人
> - the update note: the one without numbers

- The page text is the live text of 2026-11-17, split by language, with exactly those changes
  (`workshop/flyer_dive/`, built by a script from the text Steam returns, every change one exact replacement).
  Titles: "Flying Charge Overhaul (Dive, Plough, Take-off)" and 「飞兽俯冲冲锋重做」.
- Three changes are the maintainer's, shown to the owner with the final text: the log file names in the Notes
  section (three files under their new names; a fact); the Chinese page carries the two comparison pictures of
  the English half (after the split a Chinese reader would no longer see them); two verb uses of 接战 became
  近战 where 陷入近战 does not fit the sentence.
- The rewritten drafts of 2026-11-17/18 (titled "Flyer Dive & Take-off") are replaced; they stay in git
  history (`26955f3`).
- Known and left as it is: the settings page inside the game (MCT) is titled "Flyer Dive & Take-off" /
  「飞兽俯冲与近战起飞」, as built into the pack; the Workshop title keeps the old name.
- Nothing is published by this entry. The upload and the page change are asked separately (D6, D19).

### D21 · The owner's three edits to the page text; no fix-type sentences on the page (2026-11-19)

> Reading the text built under D20 (owner, 2026-11-19 afternoon):
>
> - 「新的一次俯冲从第一次被挡的位置起最多再冲 20 米，之后按原版近战。已经陷入近战的敌人不会被带着走：正在和你其他部队交战的
>   单位，或飞兽对自己已在打的近战再次冲锋，都在原地近战。 这句去掉，不用写。这种bug修复类型的文字，没必要此地无银三百两」
> - 「装了 Mod Configuration Tool（可选）可以关掉这一项，默认开 这句改成"可用MCT调整"」
> - 「每个兵模单独计算：刚挨了近战打击的兵模暂时不能起飞，其余兵模可以；体型越小等得越久。只是挨着敌人不再按住它。 改成
>   "更加合理的起飞""根据体积、兵模、接战间隔进行起飞判定"」

- Rule for this page from now on: it says what the mod does for the player, in few words. Sentences that
  describe a fix, an internal limit or how a rule is computed stay out of the page text.
- The braced-spears bullet keeps its title and first sentence; the two sentences after it are gone, in both
  languages. The rule itself is unchanged and still in the pack.
- The take-off bullet is the owner's two phrases: 「更加合理的起飞。」 as its title and 「根据体积、兵模、接战间隔进行
  起飞判定。」 as its body. His sentence is kept word for word, 接战 included, although the rest of the Chinese
  page uses the game client's 陷入近战 (D20).
- The breath bullet ends with 「可用MCT调整。」.
- The English page follows with the maintainer's translations, shown to the owner with the text: "Fairer
  take-off." / "Take-off is judged by body size, per model, and by the time since the last melee hit." /
  "Can be adjusted with MCT."
- This replaces D20's take-off wording and breath sentence. The update note (`changenote.txt`) is not changed
  by this entry: it is the note the owner chose under D20. It still lists one fix (riders coming apart from
  pegasus-type mounts); the maintainer reads the owner's remark as being about the page text, and reported
  this to him with the final text.
- Nothing is published by this entry (D6, D19).

### D22 · The text is accepted; upload now; English by the tool, Chinese pasted by the owner; push both (2026-11-19)

> Four questions in one sitting (owner, 2026-11-19 about 17:10); each was answered with its first option:
>
> - 「飞行模组的工坊页面定稿和更新说明（全文在对话里刚贴出的那条消息）可以了吗？」 → 「都可以」
> - 「飞行模组的新包（14,090,541 字节，今天在游戏里跑了 12 局全部通过）现在上传到创意工坊吗？」 → 「现在上传」
> - 「页面拆成中英两栏后，文字怎么写上去？上传工具只会写默认那一栏，分语言这一步我还没试过。」 → 「英文我写，中文你贴」
> - 「本地还没推到 GitHub 的提交推不推？飞行模组分支 5 笔，主模组 2 笔。」 → 「两边都推」

- The consent covers this one upload, this page change and these pushes (D6). The whole text had been shown in
  the same turn (D19).
- The upload tool writes the default language slot only. The Simplified Chinese slot is filled by the owner in
  the web page ("Edit title & description", language Simplified Chinese) from two text files put on his Desktop.
  Until he has done it a Chinese reader sees the English page; the question told him so.
- After the upload `main` takes the release branch (the option's own words: 「飞行模组上传成功后，主分支指到发布的那笔提交」).
- What was uploaded and how it was verified: `docs/HISTORY.md` UPLOAD-1119.

### D23 · Multi-model flyers: models that have taken off must not be pulled back to models held on the ground (2026-11-19)

> Owner, 2026-11-19 about 20:02, typed in the main mod's session (recorded here at 20:06):
>
> 「飞行mod那边有个问题，原版就有这个问题，现在我们起飞机制修改之后可能会更严重，就是多模组部队起飞后，如果有部分模组被拦截在地面上，那其他模组哪怕起飞，也会被拉回去（没法把已经起飞的兵模拉走，总是会回到那个没起飞的兵模处）。这个能不能彻底解决？然后更新飞行mod。这个问题困扰我好久了，可以单独加一个说明和对比图。」

- Maintainer's reading of one word (not the owner's): 「模组」 in 「多模组部队」 means the models (兵模) of one unit:
  harpies, pegasus knights, griffon knights and the like.
- The problem as the owner describes it, not yet measured here: a unit is ordered away; some of its models are held
  on the ground; the models that did take off cannot be led away and come back to the model that did not. He says
  vanilla does it too, and that this mod's take-off rule (per model since D3) may make it worse. Neither half is
  measured yet.
- Order of work: (1) reproduce it in the game with a per-model record, on vanilla's own rule and on this mod's;
  (2) find the engine rule that brings the airborne models back (read the code, confirm it at run time; no guess
  goes into a fix); (3) only then answer whether it can be solved completely, and build the fix; (4) in-game A/B,
  every check with its negative control; (5) the release.
- 「然后更新飞行mod」 is the owner's request for a new version once the fix is verified. The upload itself, any page
  text and any picture still go the way D6 and D19 to D21 set: asked for when the pack is ready, the whole text shown
  first, changes to the live page passed one by one.
- 「可以单独加一个说明和对比图」: the page gets a separate explanation of this fix and a before/after comparison
  picture. Both are drafted from measured runs and shown to the owner before anything is published.
- A rule change in the battle simulation means a new multiplayer agreement marker (CLAUDE.md).
- Owner, 2026-11-19 about 21:15, relayed by the coordinator (a test set-up hint, recorded 22:20), verbatim:
  「飞行mod那边如果你要复现某个兵模被卡住无法起飞，可以尝试用敌方怪步之类的进行拦截。」 Meaning: use enemy monstrous
  infantry as the interceptor. Runs so far used `wh_main_emp_inf_halberdiers` (all but one) and
  `wh3_main_ogr_inf_ironguts_0` (one run); the troll runs never loaded (docs/HISTORY.md REGROUP-1119).
- Owner, 2026-11-19 about 22:08, relayed by the coordinator, verbatim: 「我要玩一会，先不测试，继续其他任务，等我指示」.
  No in-game run starts until the owner says so.
- Owner, 2026-11-19 about 22:12, relayed by the coordinator (a correction of the test set-up, like the 21:15 hint),
  verbatim: 「还有你想要缠住飞行单位，你被攻击那一方不能开防御模式啊....」 Meaning: to tie a flyer up in melee, the
  side that is attacked must not have guard mode switched on. The harness now sets guard mode off explicitly for
  every flyer and every target and writes each unit's behaviour state at the start and at every re-attack
  (`mod/tools/pipelines/air_dive_autotest.lua`, `guard_on=<0|1>`); no earlier run of today recorded it.
- **2026-11-20 evening, the fix (maintainer's technical route under D23 and D30; not an owner ruling).** Measured
  (`docs/HISTORY.md` D23-TASK-1120 and REGROUP-FIX-1120): the pull-back is the engine's per-model charge task
  (handlers `0x142f7f600` / `0x142f8ff54`) handing an airborne model the charge command while its unit's order queue
  is empty (`unit +0x2f88` = 0); every player order seen had one order in the queue. Route:
  - Where: in the two task handlers, just before their call into the charge command (`0x142f7f706` / `0x142f8ffc4`;
    the call `[vtable + 0x4f8]` returns to `0x142f7f71c` / `0x142f8ffda`). Not the landing request: skipping only the
    landing would leave the charge command in place and the model would still fly to its target. Skipping the call
    is safe by the bytes: what it is given is a plain copy on the handler's stack (`0x142da511c` copies fields, no
    reference count), nothing after the call reads its result, and the handler then marks the task done
    (`mov byte [rbx+0x80],1`) as it does after the call, so the engine makes its next task as before.
  - When (all must hold, else the original call runs unchanged): the take-off rule is on (mode 1); the model is
    airborne (`+0x104` = 2); its unit's order queue is empty; another living flight model of the same unit is on the
    ground (`+0x104` = 0) and held by D3 (struck in melee within its own size window). So a player's order (queue not
    empty), a model on the ground, and a unit with no held model are untouched.
  - On whenever the take-off rule is on (there is no take-off switch in MCT); counted in the take-off caves' buffer
    and written to `flyer_takeoff.txt` at battle end. A test-only word in the same buffer turns only this part off,
    for an A/B with one pack (the recorder's `regroup 0`); the shipped scripts never write it.
  - Multiplayer: the take-off agreement marker becomes `FLYPINS6`.

### D24 · The two local docs commits are pushed (2026-11-19)

> One question in a sitting of three (owner, 2026-11-19 about 20:12, recorded here at 20:20):
>
> - 「本地还没推到 GitHub 的提交推不推？主模组 2 笔（都是今晚的文档与计划表），飞行模组 2 笔（都是文档，含你刚提的多兵模问题那条记录）。」 → 「两边都推」

- Pushed at 20:12: `main` from `5a98bb4` to `57ac401` (commits `2b17a85` and `57ac401`, docs only). Checked by
  fetching afterwards: the remote `main` is `57ac401`.
- The consent covers this one push (D6). This record's own commit stays local until the next push is asked for.
- Lane branch `regroup-1119` (D23) is local only.

## 2026-11-20

### D25 · Braced charge-defence infantry against a dive: settled by the engine's own physics, tunable in MCT (2026-11-20)

> Owner, 2026-11-20 about 13:29, in the main mod's session, with a screenshot of two comments on the Workshop page
> (one asks for an MCT toggle for "no dead stop on braced spears"; the other says that 3% damage is nothing when the
> dive breaks the formation so badly):
>
> 「看截图，这俩评论我觉得说得都有道理。我们现在的冲穿冲锋反制部队的改动是怎么做的？我记得原版的话冲锋反制是会增加质量/冲锋抗性来着？因为增加的冲锋抗性所以原版才会更难冲穿冲锋反制部队。我们mod是怎么做的？并没有强制冲穿吧？研究一下。」
>
> Asked the same day (about 14:00, in one sitting) how a frontal dive into braced charge-defence infantry should be
> settled from now on, he wrote his own answer instead of taking an option:
>
> 「1.增加冲锋抗性的效果。2.增加冲锋反制的造伤。3.加mct选项，让玩家可以自行调整平衡。总之，不设置条件判断来硬改，而是从游戏本身的物理引擎来解决问题。」
>
> - Size of the cost of a frontal dive into braced Charge Reflection infantry (3% of a model's maximum health today,
>   D15): 「提到 10%」
> - An MCT switch for it: 「加开关（推荐）」
> - In-game tests: 「我接下来有些会议，所有实机测试暂停，等我指示。其他方向的任务应该有一大堆没做完，不要停。」

- What he was told before he answered (from this repository's records; nothing new was measured): the mod does not
  force a charge-through and does not change the brace mass multiplier or any `_kv_rules` value. It gives the dive a
  through-goal, keeps the landing speed, and holds off the engine's "touched an upright enemy, so the order becomes a
  melee order and the unit brakes" while the landed flyer is still fast (D4, `docs/HISTORY.md` AIR-DIVE-BRACE-W1).
  Measured with the mass cut: 16 early stops in 120 dives into braced spears and halberds. So bracing barely counters
  a big flyer's dive and the price is D15's 3%. His memory of vanilla is right in substance: a standing soldier's mass
  multiplier is doubled by the two charge-defence attributes (`docs/SPEC.md`, pillar two); Charge Reflection is the
  damage attribute.
- The ruling, in the maintainer's words: (1) the engine's charge resistance has to count for more; (2) Charge
  Reflection has to hurt more; (3) the balance is the player's to tune in MCT; and there is to be no rule of the form
  "if the target is braced charge-defence infantry, stop the flyer": the outcome has to come out of the collision.
- Maintainer's readings, not the owner's words. "10%" is the size the cost should have: it is to be delivered by the
  engine's own Charge Reflection damage where that can be brought there (the game already applies
  `charge_reflect_damage_multiplier` to a diving flyer, D4's in-game measurement); D15's scripted deduction stays only
  if the engine's damage cannot be brought there, and the owner is told which it is before anything ships. "An MCT
  switch" and "MCT options" are read as one set of settings whose defaults are these choices.
- Open, and the maintainer's to settle by reading and measurement: which values carry this and whether they are pack
  rows or constants in the executable; that a `_kv_rules` value is global, so ground cavalry and monsters feel it too;
  how an MCT setting reaches a value the pack fixes at load; whether the hold on the melee-order switch is itself a
  forced outcome under this ruling. Nothing is built or verified.
- Order of work: an offline, read-only survey of the engine values and the design options (started 2026-11-20); the
  design is chosen by the maintainer and recorded here; it is built offline; it is measured in game with negative
  controls **once the owner lifts the pause**; page text and upload go the way D6 and D19 to D21 set (the page lines
  "No dead stop on braced spears" and "More Charge Reflection damage" then need the owner's item-by-item pass).
- **All in-game tests of this mod are paused from 2026-11-20 about 14:05 until the owner says otherwise.** That
  covers D23's reproduction runs. The game is not started.
- A rule change in the battle simulation means a new multiplayer agreement marker (CLAUDE.md); MCT settings follow
  the host (D14).

### D26 · The brace changes are for flyers only; charge resistance is a stat of its own (2026-11-20)

> Owner, 2026-11-20 about 14:55, in the main mod's session:
>
> 「飞行mod怎么样了？还有，冲锋反制和抵御冲锋的修改都是针对飞行部队，地面部队冲锋效果不要变。我比较好奇为什么到飞行部队身上抵御冲锋的效果就变差了，要不要换个方向，继续调整飞行单位的质量？还是继续调抵御冲锋给的冲锋抗性（冲锋抗性是个单独的属性，你去看一下，不只是质量）、冲锋反制给的伤害？」

- **Constraint (the owner's):** whatever D25 changes applies to flying units only. A ground unit's charge into braced
  infantry stays exactly vanilla. That rules out changing a global `_kv_rules` value (`bracing_*`,
  `charge_reflect_damage_multiplier`) and rules out raising a spear unit's own charge resistance for every charger.
- **He is right about the stat (read from the installed game on 2026-11-20, read-only).** The game has a unit stat
  `scalar_bracing`; the client's Chinese name for it is 「冲锋抗性」
  (`unit_stat_localisations_onscreen_name_scalar_bracing`). Three vanilla ability phases multiply it:
  `wh2_main_lord_passive_glamour_of_hoeth` ×3, `wh3_main_unit_passive_defensive_stance` ×1.25,
  `wh3_main_unit_passive_defensive_stance_buffer` ×1.1 (table `special_ability_phase_stat_effects`, read from its raw
  bytes; control: 21 rows of `stat_bonus_vs_large` parse with the same layout). This repository's records never
  looked at it: `docs/SPEC.md` pillar two describes the brace multiplier only by ranks, direction and the two
  charge-defence attributes. How the engine combines the stat with that multiplier has not been read.
- **Why charge defence does little against a flyer, as far as the records go.** In vanilla a flyer never tests it: the
  engine stops a landed flyer at the first upright enemy whatever the masses (`docs/HISTORY.md` AIR-DIVE-BRACE-W1).
  With this mod's holds the collision decides for the first time, and there a braced soldier's mass times its
  multiplier stays under every flyer's mass. Numbers from the offline survey of 2026-11-20, not re-read by the
  maintainer: Empire spearmen 100, High Elf spearmen 150, the largest multiplier seen in a run 5.43, the cap 10;
  flyers after the mass cut from 1300 (pegasus) to 4425 (star dragon). The exact rule by which the pairwise
  collision uses mass and the brace value is not recorded; that gap is the next thing to close.
- **Direction chosen by the maintainer (technical route; the owner was told):** not a deeper mass cut. Mass makes a
  flyer weaker against everything, not only against a braced line, and no cut within reason brings a dragon under a
  spearman. Instead: scale the engine's own brace value where the two bodies meet, only when the charger is a diving
  flyer, so that the collision still decides and ground chargers see vanilla; the strength is an MCT setting. The
  cost of the dive stays D15's scripted share, raised to the owner's 10%, also an MCT setting. A flyer-only factor on
  the Charge Reflection multiplier is the second step, if that code site lets the target be identified. All of this
  is unverified until the collision code has been read; if it cannot be done for flyers only, the owner is told
  before anything else is tried.
- In-game tests stay paused (D25).

### D27 · What the brace value does in a collision: D26's route would not stop a flyer (2026-11-20)

Maintainer's finding and change of route, about 15:45; no new instruction from the owner. It answers his question in
D26 (「为什么到飞行部队身上抵御冲锋的效果就变差了」) and withdraws the route D26 announced, as D26 promised.

- **What was read** (installed game 9.0.5, read-only, offline; `docs/HISTORY.md` BRACE-READ-1120). The engine keeps
  one brace multiplier per body. In the battle code it meets the body's mass in exactly one place the census found:
  the collision damage formula, where the charger's mass is divided by the struck body's mass times its brace
  multiplier, then multiplied by the relative speed and passed through the `collision_damage_*` rules. Its only other
  road into the collision is a flag, "cannot be pushed", set when brace times mass reaches
  `bracing_immovable_by_small_entity_mass` (600). The two places that honour the flag do so only for a pusher whose
  size class is at most 1 and not above the braced body's own.
- **So D26's route is withdrawn.** Scaling the brace value against a diving flyer would lower the collision damage
  the flyer deals to the braced soldiers. Nothing read says it would slow or stop the flyer.
- **Answer to the owner's question.** Charge defence was never what stops a large body in this engine. The brace
  value protects a braced soldier from impact damage and from being pushed by bodies of its own size class or
  smaller. In vanilla a diving flyer is stopped by a different rule, the engine's brake at the first upright enemy,
  braced or not (`docs/HISTORY.md` AIR-DIVE-BRACE-W1), and this mod removes that brake on purpose. What is left
  against a flyer is the Charge Reflection hit and D15's scripted cost.
- **Not known.** Which code slows a large body that ploughs through small ones; two functions are named as
  candidates and are only partly read. Whether `scalar_bracing` is the unit-level factor inside the brace
  multiplier is likely but unproven. The census has limits (see the HISTORY section).
- **Route from here (maintainer's, technical):**
  1. Offline: read the step that slows the large body. If it compares masses, the lever that fits D25 and D26 is to
     let a braced body's brace multiplier count as mass in that comparison when the pusher is a diving flyer. That
     uses the engine's own number (ranks, facing, the charge-defence attributes, charge resistance); ground chargers
     see vanilla; the strength is an MCT setting. If masses are not compared there, the owner is told.
  2. Offline, independent of 1: D15's cost from 3% to the owner's 10% as an MCT setting with the master switch
     (D25), and a flyer-only factor on the Charge Reflection multiplier. The reflection code names the struck
     charger, so flyers can be told apart there; the patch is designed but not assembled.
  3. Needs the game (paused, D25): a passive probe that logs the flyer's speed and the pair results each tick, to
     confirm 1, then the standard runs.
- Still no deeper global mass cut (D26's reason stands).

### D28 · All flyer mod work moves to this repository's own session (2026-11-20)

> Owner, 2026-11-20 about 16:05, in the main mod's session:
>
> 「这样，飞行mod的所有更新、信息、内容、规则、要求、历史记录，等等等等，所有东西，全部做好交接，发送给飞行mod仓库的会话（我那边开了新会话），所有飞行mod的更新、开发都在那边进行。」

- From this statement on the main mod's session does no flyer work: no research lanes, no documents, no commits in
  this repository. A flyer question asked over there is passed on to this repository's session, not worked on there.
- The handover is `docs/research/2026-11-20-handover.md`: every statement the owner made about this mod on
  2026-11-20, what was read and by whom, what he has and has not been told, what is owed. The three research reports
  of that day are beside it. The commit that adds them is the main session's last one here.
- Handed over unfinished: D25 to D27 (nothing built, nothing measured; the newest reading, BRACE-READ-1120b, has not
  been re-read by anyone and has not been reported to the owner), D23 (not started), the unpushed docs commits
  (a push needs the owner's consent), and the pause on all in-game tests (D25), which only the owner lifts.

### D29 · Stopping a dive at a braced line: extend the engine's "cannot be pushed" rule; mass cut as the fallback; the pause is lifted (2026-11-20)

> Owner, 2026-11-20 about 16:40, in this repository's session, answering one set of questions after being told that the
> engine's physics can only make a braced line hurt more, not stop a flyer:
>
> - Stop the flyer or not (options: extend the engine's "cannot be pushed" rule to a diving flyer / do not stop it,
>   only more damage / a rule at the brake moment): 「1+加伤害，如果不行就减飞行单位的质量」
> - Lift the in-game pause for a log-only probe: 「解除，直接跑。」
> - Push the docs-only commits on `main`: 「现在推」

- **Verified before he was asked** (`docs/HISTORY.md` VERIFY-1120c): the maintainer re-read the addresses
  BRACE-READ-1120b rests on; every one read as the lane said. Mass enters the impulse function `0x142f8d520` and the
  priority test `0x142f95da0` only as stated; neither writes the pusher's velocity. "Nothing slows a large body by the
  small bodies' mass" is still "not found", not "proven absent".
- **The ruling, in the maintainer's words:** (1) a diving flyer is to be stopped, if at all, by the engine's own
  "cannot be pushed" rule (`bracing_immovable_by_small_entity_mass`, brace × mass ≥ 600), extended so that it counts
  against a diving flyer as it counts against a small body (lever A of BRACE-READ-1120b); (2) plus more damage: D25's
  10% cost and a flyer-only factor on Charge Reflection, both MCT settings with the master switch; (3) if lever A, once
  measured, does not stop the flyer, the fallback is a deeper cut of the flyers' mass. That fallback is the owner's
  call and overrides D26's and D27's "no deeper mass cut" for this case; how deep is measured, then reported.
- No rule at the brake moment (option C), as D25 said.
- **The in-game pause (D25) is lifted.** The first run is the log-only probe of BRACE-READ-1120b's unknowns (what the
  `+0x1b0` mark does, whether lever A's flag is reached, what takes the flyer's speed in the block). The machine checks
  of CLAUDE.md still apply (the owner's games, one heavy job at a time, said before it starts).
- Push consent: the docs-only commits on `main` as of this decision, this once.

### D30 · The next version ships the braced-line work and the pull-back fix together (2026-11-20)

> Owner, 2026-11-20 evening, in this repository's session: 「汇报进度，开始推进，发布新版更新」. Asked whether the next
> version waits for both open items (D29's braced-line work; D23's pull-back of models that took off) or ships each as
> it is checked, he chose: 「两件一起发」.

- The next upload carries D29 and D23 together, each built and checked in game first. The upload itself, the page
  text and the D23 comparison picture are still each shown to him and need his go-ahead (D6, D19 to D21, D23).
- Correction of the record: `docs/STATUS.md` and the handover said D23 was "not started". Branch `regroup-1119` has
  three commits from 2026-11-19 evening (`54cf6ce`, `0389a23`, `a71871b`): a per-model recorder, six trace caves and a
  probe-backed partial root cause (an airborne idle model is given a ground enemy as command target, the engine asks
  it to land, it flies back); the unit-level caller is not yet found; guard mode is now set off and recorded in every
  run. None of it is on `main`.

- **2026-11-20 约 17:40, correction to D27 (maintainer's reading, `docs/HISTORY.md` PAIR-SOLVER-1120):** D27's
  "the brace value only enters the collision damage formula" is wrong. The real pair solver `0x14317768c` multiplies a
  braced, front-facing enemy's mass by its brace multiplier when it computes the velocity correction (re-read at
  `0x1431781ee` / `0x1431781fe`). What keeps a big flyer from slowing is the solver's size-tier share (0.8 / 0.2 /
  0.1 / 0 for tier gaps 1-4, re-read). So D25's "charge resistance counts for more" can be done inside the engine's own
  formula: for a diving flyer only, raise the braced soldier's effective mass and the flyer's tier share there, as MCT
  settings. D29's lever A is dropped (BRACE-PROBE-1120); a mass cut stays the fallback (capped by the same share).
  Not yet measured: whether the solver's result reaches a landed flyer in game.

### D31 · The braced-line build: braced mass and the flyer's share in the pair solver, the 10% cost, all in MCT (2026-11-20)

Maintainer's technical route under D25, D26 and D29 (with the correction to D27 recorded under D30); no new
instruction from the owner. Built offline on branch `brace-solver-1120`; nothing of it has run in game.

- **Where:** the engine's own pair solver `0x14317768c`, at the 26 bytes `0x1431781e9`..`0x143178202` where it
  multiplies a braced body's mass by its brace multiplier (`docs/HISTORY.md` PAIR-SOLVER-1120, PAIR-PROBE-1120). A
  new dive cave `dv_brace` there does exactly what those bytes do, then, only when the engine itself counted a body's
  brace (`r12b` for body A, `r13b` for body B: enemies, braced, the other in its front) **and** the other body's
  entity is a flyer in a landed dive (own or ridden flight controller, `+0x104` 0, `+0x710` not 0, the dive caves'
  test): the braced body's mass is multiplied again by **k**, and the flyer's size-tier share (`xmm12` when the flyer
  is A, `xmm6` when it is B) is raised to at least **s\***. Nothing else changes: ground chargers, an unbraced or
  side-on soldier (the engine's own flags are 0), a flyer still in the air or one that has stopped flying, the
  position push before the block (it has already used the shares). The same buffer as the other dive caves; mode 0
  or a zero setting word is the vanilla bytes' result exactly.
- **Defaults, from the solver's formula** (`mod/tools/lib/air_dive_rules.py`): per contact the flyer keeps
  `1 - s·(1+e)·M'/(m + M')` of its momentum (s its share, e = 0.3 read in game, m its mass, M' the braced soldier's
  mass × brace × k). The pegasus knights today: 0.8 × 1.3 × 543 / (1,300 + 543) = 0.306. The star dragon today:
  0.1 × 1.3 × 543 / (4,425 + 543) = 0.014. With **s\* = 0.8** (the engine's own share one size tier apart) the
  dragon matches the pegasus when k × 543 / 4,425 = 543 / 1,300, so **k = 4,425 / 1,300 = 3.40**: the dragon then
  0.306 (lane's "per contact" figure 24.5%, against 1.1% today). The same defaults also raise every other flyer
  against that soldier: pegasus 0.306 → 0.610, manticore 0.063 → 0.541, griffon knights 0.031 → 0.538. That is
  what "charge resistance counts for more" does when it is one rule for all flyers; the in-game runs measure it
  and the owner is told before anything ships.
- **D15's cost:** 3% → **10%** by default (D25), the same share for every body size, an MCT slider 0–25 (%); 0 means
  no cost.
- **MCT:** one master switch (default on) and three sliders (k 1.0–10.0, s\* 0.00–1.00, cost 0–25%), in the mod's
  existing MCT section beside the breath switch. Master off = `dv_brace` gives the vanilla result and the D15 cost
  is not taken. Without MCT the defaults apply. A multiplayer campaign battle uses the settings MCT hands every
  machine (the host's, D14). **Maintainer's call:** a multiplayer battle outside a campaign uses the defaults,
  because each machine there reads its own MCT values and these settings change the battle simulation (the breath
  switch stays on there for the same reason, D14).
- **Multiplayer agreement marker:** the dive caves' marker `FLYDIVE4` → `FLYDIVE5`.
- **Not in this batch:** the flyer-only factor on the Charge Reflection multiplier (site `0x142e600af`). It needs
  its own cave, its own emulator cases and its own measurement; D25's "Charge Reflection hurts more" is carried by
  the 10% cost until then.

### D32 · Braced line against a dive: lighter defaults, measured again (2026-11-20)

> Owner, 2026-11-20 about 21:35, in this repository's session, shown the five runs of `docs/HISTORY.md` BRACE-AB-1120
> (manticore stopped in 0.2 s, star dragon in about 10 m), asked how heavy the default should be:
> 「调轻一档再量(推荐)」

- The defaults of D31 (k 3.4, s* 0.8) are too heavy. Target, in the maintainer's words: a big flyer goes a few metres to
  a dozen metres into a braced line before it stops, not dead on contact. The maintainer picks the new defaults from
  the formula, measures them in game on the same scene, and reports the numbers before the release (D30). Players can
  still set anything in MCT.

### D33 · The flyer release goes first; the main mod's tests wait (2026-11-20)

> Owner, 2026-11-20 about 22:04, in this repository's session: 「继续，你这边先走，发完新版本收口后再测试主mod」

- The machine goes to this mod's release (D30: braced line + pull-back fix) until it is uploaded and closed out; the
  main mod's session was told the same minute and asked not to start new heavy jobs until then (its running job is
  its own to finish or stop; this session does not touch it).
- Defaults for the braced line: k 2.0, s* 0.5, cost 10% (`docs/HISTORY.md` BRACE-LIGHT-1120; D32's lighter level), as
  the maintainer proposed with the numbers; the owner did not object.
- Still owed before the upload: integration of the two branches, a few more fix-on runs for D23, a full-pack smoke in
  game, the changenote and page lines (owner passes them one by one, D19-D21), the D23 explanation and comparison
  picture (D23), then the owner's go-ahead for push and upload.

### D34 · Release texts: the owner writes the text requirements; no upload yet (2026-11-20)

> Owner, 2026-11-20 about 23:00, answering the release questions after the regression (`docs/HISTORY.md`
> RELEASE-INGAME-1120 on branch `release-1120`):
> - The D23 comparison picture (top-down paths from the recorder): 「只放更新说明里提一句」
> - Upload and push now: 「先不更新，我给你文本要求」
> - The changenote draft and the four page-line changes: not answered.

- No upload, no push, no page change until the owner's text requirements arrive; then the changenote and page lines
  are rewritten to them and shown again. The picture is not put on the page; the changenote gets one sentence about
  the pull-back fix instead.
- Maintainer's assumption for the unanswered items, until the owner's text says otherwise: the changenote draft and the
  four page-line changes stay drafts, nothing is applied.

### D35 · Release text and the recorded comparison (2026-11-20)

> Owner, 2026-11-20 about 23:10, in this repository's session:
>
> 「1.新的“不被拉回”对比图需要实机录制，用奸奇神选长戟做地面目标，巨龙马做飞行单位。
> 2.mod文本描述不要此地无银三百两。跟原先保持一致，只说“显著增加了冲锋反制伤害”、“不那么likely冲穿高冲锋抗性部队”，等等。其余改动同理，只说正向事实，不要打补丁式叙述。
> 3.只更新英文，中文页面分开的，需要我手动去黏贴。
> 4.我们更新完成后，就允许主mod实机测试。
> 5.更新文本改好之后给我看。包括跟现有文本的对比。」

- The pull-back comparison (D23) is recorded in game: Tzeentch Chosen with halberds as the ground target, the "巨龙马"
  flyer as the flying unit (unit keys to be read from the game data, not guessed), fix off vs on, same scene.
- Page and changenote text: same style as the live page; positive facts only (e.g. "significantly more Charge
  Reflection damage", "less likely to plough through units with high charge resistance"); no fix-style or
  defensive sentences. Only the English text is written for upload; the Chinese page is pasted by the owner.
- The new text is shown to the owner with a comparison against the live text before anything is uploaded.
- Once this version is uploaded and closed out, the main mod's session may run its in-game tests (supersedes the
  hold in D33 at that point).

### D36 · Final page wording; release once the comparison is added; a take-off question (2026-11-20)

> Owner, 2026-11-20 about 23:40, in this repository's session:
>
> 「No dead stop on braced spears. Infantries no longer freeze a landing flyer on first contact. Although, units with
> high charge resistance are much less likely to be ploughed through. This can be adjusted with MCT.
>
> 这么说就行，我删掉的那些全是“此地无银三百两”式句子，没必要。其他可以，加上对比图就行，发布吧。」
>
> And, on the recording failing to show a pull-back (Chosen halberds never tied the Great Longma Riders down):
> 「额，那有问题啊。神选者长戟理论上是有很高的反大型命中率的，不可能没法困住巨龙马骑兵。是不是我们的起飞规则让这些飞行部队太过于容易起飞了？」

- The English page line is the owner's text verbatim (branch `release-1120`); the other three line changes and the
  changenote stand.
- Go-ahead for push and upload once the comparison is added: this once, for this version.
- The take-off question is measured before the upload: the same scene with the game's own take-off rule and with this
  mod's rule; if this mod's rule lets the longma leave much more easily than the game's own, that is reported and
  treated before anything ships.

### D37 · Take-off one second harder per body size; a great longma must not leave more easily than a griffon (2026-11-21)

> Owner, 2026-11-20 about 23:55, in this repository's session, shown that with this mod's per-model rule unhit models
> leave right after the order while the game's own rule holds the whole unit about 3 s
> (`runs/tk_van_longma`, `runs/tk_mod_longma`):
>
> 「1，但是略微增加起飞难度。我们mod的起飞条件应该是根据不同体型逐个兵模计算脱战时间来判断是否允许起飞，那这个时间长短是不是需要调整？各体型增加一秒的脱战时长起飞条件试试看？」
>
> On the recording: 「2。龙马不管是我们mod的改动还是原版，应该都是比狮鹫更难起飞的。如果不是，那一定有问题，需要找到原因」

- Keep D3's per-model, by-size rule; add one second to every size's window (small 4.5 → 5.5 s, medium 4.0 → 5.0,
  large 3.5 → 4.5, very large 3.0 → 4.0), then measure. A take-off rule change means a new take-off multiplayer marker.
- Investigate why the Great Longma Riders leave melee more easily than griffon knights, under the game's own rule and
  under this mod's; the owner's expectation is the opposite. Find the cause by measurement before the comparison is
  recorded with the longma.
- The upload (D36) waits for both.

### D38 · Why the great longma leaves easily; the owner keeps only the +1 s (2026-11-21)

- Cause, measured (lane `takeoff-longma-1121`, re-checked by the maintainer on the E lines): under this mod's rule an
  unhit model's take-off countdown runs out during the fight, so at the away order most unhit models are at 0 and leave
  at once (`runs/tk_mod_longma`, E 24300: most models `:0`); under the game's own rule every model in contact is reset
  to 30 and waits about 3 s (`runs/tk_van_longma`, E 24300: `:29`/`:30`). A longma unit has 24 medium models and the
  Chosen hit only 8-13 of them; a griffon unit has 4 very large models and all are hit. Size mapping is right (longma
  medium = 5.0 s after D37, griffon very large = 4.0 s). D3 had replaced the game's 3.0 s single-model rule.

> Owner, 2026-11-21 about 00:15, asked whether a model in contact but not hit should also wait (as in the base game),
> or every model at least 3 s, or only the +1 s: 「只加 1 秒」

- Only D37's +1 s per size ships; unhit models keep leaving at once. Built on `release-1120` `725e1ff` (windows 55 /
  50 / 45 / 40 ticks, take-off marker `FLYPINS7`; suite 296 passed).
- The comparison is recorded again with the longma on the new pack.

### D39 · Every model waits at least the game's 3 s; the +1 s per size stays (2026-11-21)

> Owner, 2026-11-21, replacing D38's choice, to the same question (options: 1 a model in contact also waits, as in the
> base game; 2 every model waits at least the base game's 3 s after the away order, in contact or not; 3 only the +1 s):
> 「2+3，必须等3秒，然后各体型加1秒」

- A flying unit that is in a fight: after the away order every one of its models on the ground waits at least 3.0 s
  (30 ticks, the game's own take-off timer), touching an enemy or not. A model hit within its size window still waits
  out that window (D37: 5.5 / 5.0 / 4.5 / 4.0 s), then the 3.0 s timer.
- "In a fight" is judged like D3, by melee hits, not by contact: a melee hit on any model of the unit within the last
  3.0 s. A unit nobody hits (out of combat, or fighting something that does not strike back) takes off as before.
- Maintainer's route (technical, not asked): the hit recorder also stamps the unit; while a model is on the ground
  (flight phase 1) the hold answer is "held" when the unit's stamp is younger than 30 ticks, so the engine keeps the
  countdown at 30 and the away order starts from a full 3 s. After the order (phase 2) only the model's own window holds.
- Battle-sim change: take-off marker `FLYPINS7` -> `FLYPINS8`. Checked in game with the great longma against the Tzeentch
  Chosen halberds before release (models still on the ground at the order wait 3 s or more).

### D40 · The pull-back comparison is filmed with griffons; the take-off line gets a sub-bullet (2026-11-21)

- Measured first (`TAKEOFF-UNIT-1121` on `release-1120`): after D39 the great longma unit leaves together, so no
  model is airborne while another is held, and the pull-back cannot be filmed with longma.

> Owner, 2026-11-21, asked what the comparison should use (griffons, or no comparison): 「Film with griffons」
> Asked whether to add the 3 s rule to the English "Fairer take-off" line: 「可以换行然后加一个子句bullet，简要说一下规则。」

- The comparison: same Tzeentch Chosen halberds, griffon knights (`wh2_dlc15_hef_inf_mistwalkers_griffon_knights_0`)
  as the flyer, fix off / fix on, on the D39 packs.
- The English page: under "Fairer take-off", a nested bullet that states the take-off rule briefly; shown to the owner
  before upload (D35: positive facts only).

### D41 · The comparison moves to the Empire halberdiers; no pull-back, no clip (2026-11-21)

- Measured (`runs/recg_off`, `runs/recg_on`, D39 packs): griffon knights against the Tzeentch Chosen halberds pulled
  back 0 times with the fix off or on (`rg_would = 0`, `rg_skipped = 0`): after D39 the unit leaves together.

> Owner, 2026-11-21, asked whether to try the one scene that pulled back before (griffons vs Empire halberdiers,
> 9 / 3 / 3 with the fix off) or release without a clip: 「Try Empire halberdiers」 (if it still does not happen,
> release without a clip).

### D42 · The dropped attack order is fixed before release (2026-11-21)

- Measured (`ORDER-DROP-1121` on `release-1120`): an attack order on another unit, given while some models of a flying
  unit are still in melee, is dropped some seconds later and the unit hovers; the same happens with the flyer mod not
  loaded (`runs/sw_pure1`: order at 26.5 s, queue empty at 41.8 s, hovering to the end). Not caused by this mod.

> Owner, 2026-11-21 (had noticed it playing himself: 「我下达了攻击另一只部队的指令，好像不是特别流畅？」), asked
> whether to release now or first make such an order stick: 「Fix the dropped order first」

- Release waits. The maintainer finds where the engine drops the order (probe first), then proposes the fix; the change
  is flyers only and is checked in game against the same scene before release.

### D43 · The dropped-order fix is for the player's flying units only, while the unit is split (2026-11-21)

> Owner, 2026-11-21: 「这项改动仅对玩家生效。很多时候玩家用步兵去拦截AI的部队，就是靠的这个特性，不然AI的部队会不被步兵攻击拦截。或者你有没有更好的方法？」
> Asked whether to limit it further to the time the flying unit is split (some models in the air, some held on the
> ground): 「1。不过我感觉1和2没区别就是了。你同时思考有没有更优雅更原理性的解决方案，总感觉这样条件判断有点"作弊"的意思」

- Scope: only units the player controls, only flying units, only while part of the unit is airborne and part held.
  AI units keep the game's own handling (infantry can still pin them by making their orders drop).
- The owner wants a more principled fix than a condition patch if one exists: the maintainer first finds why the
  engine drops the order (probe-backed), then proposes the fix that follows from that cause, condition patch as fallback.

### D44 · One rule for player and AI: the order stays, held models keep trying to take off (2026-11-21, replaces D43)

> Owner, 2026-11-21, on D43: treating AI and player apart feels odd; AI flyers must still be pinnable by the player's
> infantry. Asked: one rule for both sides — the order is no longer dropped because the whole unit cannot leave melee;
> airborne models follow the order, models held by hits stay by the take-off rule; interception comes from "hit means
> you cannot fly off", not from the game dropping orders: 「1。那因为被攻击而无法起飞的空中部队，应该依旧继续尝试起飞并执行新命令，只不过因为被攻击，所以无法正常起飞，是这样吧？然后新命令不会被打断。」

- Yes, that is the rule: the new order is not interrupted; a held model keeps trying to take off and carry it out, and
  lifts as soon as the take-off rule lets it (its size window after the last hit, then the 3 s timer); then it follows
  the order. Player and AI alike.
- Next: find the engine code that drops the order (probe-backed), make it keep the order for flying units, check in
  game that both the player's order sticks and that infantry still pins an AI flyer's hit models.

### D45 · The leftover bobbing on landing is found and removed in this release too (2026-11-21)

- Measured (heights from the recorder's P lines, `takeoff-longma-1121/bob2.py`): after half a unit has landed, without
  the mod (`runs/pop_pure2`, `pop_pure3`) 3-8 models per unit are still up and move up and down; with the mod, 5 of 6
  landings checked (`sw_mod1`, `rec3_on`, `recg_on`) had none bobbing, 1 (`sw_mod1` lane 1) had 2 models that dropped
  and rose again once each.

> Owner, 2026-11-21 (had seen one or two models bob while the rest had landed): asked whether to remove the rest now
> or later: 「这次一起查清根除」

- Release waits for both: the dropped order (D42/D44) and the leftover bobbing. Probe first, root cause, then the fix.

### D46 · The straggler bob (vanilla too) is found and fixed before release (2026-11-21)

- Found (release-1120 `docs/HISTORY.md` STRAGGLER-1121): the remaining landing bob starts at one model whose start
  charge task never runs; it lands at its deploy spot, the unit splits into two controllers and the airborne models
  abort their landing. Vanilla does it too (1 of 28 units without the mod, 3 of 28 with it).

> Owner, 2026-11-21, asked whether to fix it now or after release: chose 「继续查到底再发」.

- Release waits for it: probe why that model's task is not run, fix the cause, check in game.

### D47 · Release now with the agreed text; the two fixes get no changenote lines (2026-11-21)

- Both D44 (dropped order) and D46 (straggler landing bob) are fixed and checked in game (release-1120
  `docs/HISTORY.md` CWINGAME-1121). Asked whether to add two changenote lines for them.

> Owner, 2026-11-21: 「这两条不用加，直接按照我们想去定好的文案发就行」

- The changenote and page text stay as already agreed (`workshop/flyer_dive/changenote.txt`, `en/description.txt`).
  This is the owner's go-ahead for this release: merge `release-1120` into `main`, push, upload with steamcmd
  (the owner logs in), post-upload checks per `docs/WORKSHOP.md`.

### D48 · The page's take-off line goes back to the general wording, no numbers (2026-11-21)

> Owner, 2026-11-21, on the nested take-off bullet (5.5 / 5.0 / 4.5 / 4.0 s, at least 3 s): 「这个改回只说根据体型和兵模决定起飞难度之类的吧。之前好像就是这么说的？」

- Yes: before D40 the line ended at "Take-off is judged by body size, per model, and by the time since the last melee
  hit. Models that have taken off fly on with their unit's orders." The nested bullet is removed from the English and
  Chinese pages; the changenote line stays as released.

### D49 · Notes gain a time-zone line and a promise to answer comments (2026-11-21)

> Owner, 2026-11-21: 「notes那里加一条时区说明，然后说我会尽量及时回复评论。」

- Time zone taken from the owner's machine (Windows `Eastern Standard Time`): US Eastern Time. Added after the log-file
  line on both pages; the English page goes live with a description-only update, the Chinese slot is pasted by the owner.

### D50 · Later items after D30: licence added, real multiplayer done, slide already solved (2026-11-21)

> Owner, 2026-11-21, on the items left after the release: 「1我们现在是怎么做的？冲锋反制现在怎么对飞行部队造伤的？2我们后来不是解决了吗？我记不清了。5做掉，然后推送。6已经完成，没有问题。」

- Charge Reflection on flyers (answered): D15's dive cost, 10% of each paying model's maximum health once per dive
  at the front contact with a bracing Charge Reflection soldier (D31/D33, MCT 0-25%), on top of the game's own
  doubling; the flyer-only factor at `0x142e600af` (D31) is still not built. No ruling on it yet.
- Slide after a landed charge: already solved on 2026-11-14 (round 3, the 20 m window) and refined on 2026-11-17;
  `docs/STATUS.md` had it as "not started" by mistake, corrected.
- Licence: MIT for this repository's own code and documentation (`LICENSE`); game data and third-party parts excluded.
- Real two-player multiplayer: the owner tested it, no problems.

### D51 · Charge Reflection on flyers: the engine's own reflection multiplier, doubled for flyers only (2026-11-21, replaces D15's cost)

> Owner, 2026-11-21, on D15's flat dive cost (10% of maximum health once per dive): 「不能这么做。这么做治标不治本。必须从原理上出发，从物理引擎的角度让冲锋反制造伤增加。改成只对飞兽生效加倍。」

- **What changes.** D15's dive cost (the `dv_cost` cave, its anchor `dv_facing` and `lib/dive_cost.lua`, which took
  a share of maximum health through a battle-script call) is removed. In its place, a cave `dv_reflect` at the
  engine's own Charge Reflection multiply (`0x142e600af`, `mulss xmm8, xmm7`, xmm7 = kv
  `charge_reflect_damage_multiplier` 2.0, inside the melee damage calculator `0x142e5fcb0`) multiplies the damage
  factor once more when the charger being hit is a flyer.
- **Which hits.** Only hits the game itself already counts as Charge Reflection (every gate before the multiply is
  the engine's: target state, the striker's charge_reflection attribute, the striker braced, the charger's charge
  factor at least 0.7). The cave adds no hit and no condition of its own beyond "flyer".
- **Flyer.** The charger's entity, read through the charger's own vfunc `+8` (the getter the engine calls there), or
  the entity it rides (up to 4 links, the same chain as `dv_brace`), carries a flight controller (`+0x128` not 0).
  Not limited to the landed dive: a flyer charging on the ground into braced Charge Reflection is hit by the same
  rule (the owner's words are "only for flyers").
- **Factor.** Default 2.0 (the engine's ×2 becomes ×4 for flyers). MCT slider in the braced-line section, replacing
  the dive-cost slider: 1.00-4.00 in steps of 0.25, 1.00 = base game. The braced-line master switch off = 1.00.
- **Known limit, from measurement (HISTORY D15-ANALYSIS-1118).** At the dive's own contact the engine's reflection
  gates often do not hold (no hit counted as reflection there); the doubling then acts on the reflection hits that do
  occur, mostly in the melee after the landing. The in-game A/B measures how much damage this is.
- The dive mark (`dive_mark_asm.py`, armed / stamped by the dive caves) stays as it is: nothing reads it once
  `dv_cost` is gone, but removing it changes the bytes of the eleven dive caves; that cleanup is its own batch.
- Battle-sim change: the dive marker goes from `FLYDIVE5` to `FLYDIVE6`.

### D52 · The opening paragraph names the two unit-cohesion fixes (2026-11-21)

> Owner, 2026-11-21: 「还有说明文字里，为什么没有"多模组部队部分模组起飞后不会被拦在地面的兵模拽回/不听指令"？这一点和整队一起降落那个，一起在最上面flying charge overhaul那个段落结尾处一起简短的提一下。这两个改动很关键。」

- One sentence added at the end of the opening paragraph on both pages: whole units land together (D45/D46), and
  models that have taken off keep following orders instead of being pulled back by models held on the ground
  (D44). The bullets below stay as they are.
- Owner, same day: 「还有下面正文，为什么没有起飞后不被拽回那点？」 The take-off bullet's last sentence now says it
  too: models that have taken off fly on with the unit's orders and are no longer pulled back down by models held on
  the ground (Chinese 「指令」 for "orders", the owner's word).

### D53 · D51 ships without an in-game run; the page and the update note say what changed (2026-11-21)

> Owner, 2026-11-21, after the question whether swordsmen were measured: 「不用再测了，直接做完剩余任务，发布更新，然后把中文版文字给我」

- No in-game A/B for D51 and no swordsmen run: the release goes out on the offline evidence (emulator cases and mutants,
  the exe site check, full pytest, the built pack probed). HISTORY says so as "not run in game".
- The page's Charge Reflection bullet now says flyers take twice the base game's reflection damage, inside the
  game's own damage calculation; the update note names the change, the new MCT slider and the multiplayer split.

### D54 · "Whole units land together" and "no bounce after landing" are two bullets (2026-11-21)

> Owner, 2026-11-21: 「整队一起落地 和 多兵模飞兽不会在领头落地后又被拉回空中 不是一个改动」

- Two bullets on both pages: whole units land together (D46: no single model lands alone at its starting spot and
  splits the unit) and no bounce after landing (multi-entity flyers are not pulled back up when the leader lands).
  English page goes live with a description-only update; the owner pastes the Chinese slot.

### D55 · Common knowledge is not spelled out to players (2026-11-21)

> Owner, 2026-11-21: 「新旧版本联机时互不配对、联机按主机设置走、需要更新...等等等等，这些都是常识，没必要一一说明。」

- From now on the update note, the page and comment replies leave out such things (old and new versions do not pair,
  multiplayer follows the host's settings, players must update). The marker bump itself stays (code).
- `docs/WORKSHOP.md` rule changed accordingly; the repo's update note drops its multiplayer line. The note already
  uploaded with this release stays as Steam holds it.

### D56 · SFO submod: SFO's numbers stay, only what the dive needs is added (2026-11-21)

> Owner, 2026-11-21: 「接下来我们来做SFO的submod。你去看下我们现在的评论区，然后研究SFO那边怎么做适配。」
> Asked whether our per-flyer speed and mass tuning should sit on top of SFO's numbers: chose "Keep SFO's numbers".

- Finding (`docs/research/2026-11-21-sfo-compat.md`): our pack's whole vanilla rows overwrite SFO's on every flyer
  land unit (health on 332 of 335), on 134 entities, 142 weapons and 3 mounts; that is the 9K -> 6K players saw.
- The SFO submod starts each row from SFO's and changes only the columns the dive itself needs (animation tables,
  the charge weapons' collision targets and clones, the entity's turn / deceleration / jump / charge-distance /
  locomotion cells). Our `mass` cut and `flying_charge_speed` are not applied on SFO's rows. It loads above SFO and
  the main pack. Which entity cells count as "what the dive needs" is to be pinned against the code before building.

### D57 · How the SFO submod is built and why it wins (2026-11-21)

> Owner, 2026-11-21: 「继续，完成SFO子模组后通知我」 (building D56).

- Pack `!flyer_dive_takeoff_sfo.pack`, its table fragments `!flyer_dive_takeoff_sfo`. Measured rule (HISTORY, the
  withdrawn balance submod): the pack or fragment whose name sorts first wins a row. SFO's fragments are `#SFO_hero`,
  `SFO_data`, `SFO_units` in `sfo_grimhammer_3_main.pack`; `!` sorts before `#`, letters and `f`, in plain and in
  case-blind order, so the submod wins over SFO and over the main pack on both levels.
- Built by the same build code, reading the installed tables with SFO's rows laid over them (SFO's row replaces
  vanilla's by key, SFO's new keys added) for land_units, battle_entities, mounts and melee_weapons. On that base the
  entity rule runs with `mass` and `flying_charge_speed` left alone (D56); everything else is the main pack's rule.
- Shipped: only rows whose key SFO defines in that table, plus the `_dive` weapon clones whose source weapon SFO
  defines. Animation tables, scripts and every other row stay in the main pack; the submod needs both SFO and the
  main pack.

### D58 · Publish the SFO submod; the two pages link each other; look into the official launcher (2026-11-21)

> Owner, 2026-11-21, after reading the drafts: 「1.SFO子模组前置记得加上原先的模组。2.飞行模组本mod和SFO子模组的介绍里都要互相给链接。其他没问题，发吧。另外原版启动器的问题还是查一下吧，毕竟不止一个人说了，尽量看看能不能找到问题」

- The SFO submod's requirements name Flying Charge Overhaul with a link, and the Workshop item lists it (with SFO
  and memreader Plus) as a required item. The main page gets a line linking the SFO submod; the submod page links
  the main mod. Both languages.
- Publish: new Workshop item from the lane's build, cover = the main mod's cover, tags `mod` and `battle` (steamcmd
  writes none; set afterwards as in FLYER-TAG-1116). The lane merges into `main` and is pushed.
- The official launcher not listing the mod (several comments): investigate with probes, report the cause.

### D59 · No flyer carries a collision attack; flyer damage is impact only (2026-11-21)

> Owner, 2026-11-21 (relayed from the main-mod session): 「飞行mod那边有反馈说蝙蝠怒妖一类的小型飞行单位过强，可是我们的mod的冲锋效果不应该是根据质量和速度来决定的吗？……你看下什么情况」
> Then: 「冲击和碰撞是两种不同类型的伤害，原版中，碰撞是只有战车和大型反步巨兽才有的，我们这些飞行单位就不应该有任何碰撞攻击。而冲击攻击则是原版陆地骑兵就有的，我们这里要的就是冲击伤害，这个东西只看质量和速度。」

- Impact (pushing men over, knock-downs and the damage they bring) is the engine's own mass x speed calculation; it
  is what E6 asked for and what the dive relies on. The collision attack (`melee_weapons.collision_attack_max_targets`:
  a free melee strike on every enemy a moving model runs into, at the weapon's damage, mass ignored) is what CA gives
  chariots and large anti-infantry monsters. W16 (2026-11-12) gave it to every flyer; that is withdrawn.
- `IMPACT_STAGE` becomes "A": no flyer weapon gets a collision attack, none is cloned, no land unit is repointed.
  CA's own flyer weapons that already carry one (skycutters, dread abyssal terrors, the burning chariot) stay as CA
  ships them; the SFO submod keeps SFO's weapons as SFO ships them (D56).
- Measured before the ruling (`docs/HISTORY.md` SMALLFLYER-1121): the collision attack made bats, furies and harpies
  2.7-4x vanilla's damage; at the engine's smallest setting (1 target, recovery 1 per second) they stayed 2-3x.

### D60 · Furies charge at vanilla speed; light bodies deal little impact; measure before strengthening (2026-11-21)

> Owner, 2026-11-21: 「怒妖冲锋速度调回原版，现在的太强了。这些小型（低质量）单位的冲击伤害应该很低，巨兽应该较高（但是因为模组少所以冲击总伤并不过高），冲击伤害最高的理论上应该是马鹫、奸奇末日骑士、巨龙马这类飞行重骑兵。这是我猜的，不是标准，但小型单位不应该造成过高冲击伤害（质量低）。……现在削了这部分，是不是应该加强冲击伤害呢？比如回调质量之类的？应该需要实机测试测量来决定。」

- The five furies bodies take vanilla's flying charge speed, 13 (was 17).
- Principle (the owner's expectation, not a hard standard): low-mass bodies deal little impact; monsters more, in
  total limited by their few models; flying heavy cavalry (royal hippogryph knights, Tzeentch doom knights, jade
  longma riders) the most.
- Whether to strengthen impact now that D59 removed the collision attack (for example by undoing the mass cut) is
  decided from in-game measurement: heavy flyers with and without the mass cut, against the same swordsmen, with
  vanilla ground cavalry as the reference.
- Owner, same day: 「冲击伤害是及时计算的，所以应该算前1-3秒，5秒太久了。」 Impact is read as the target's hit points
  lost in the first 1, 2 and 3 s after first contact (same ruler for flyers and ground cavalry).

### D61 · Undo the mass cut; braced lines are held by the braced-line rule (2026-11-21)

> Owner, 2026-11-21, asked after the brace test whether to undo the cut: chose 「取消下调」. Earlier the same day:
> 「当时让大体型部队质量下调是为了不让它们过于容易冲穿高冲锋抗性的步兵吧？不要忘记考虑这一点。」

- The cut (large x0.85, very large x0.75, AIR-DIVE-BRACE-W1 / D10) existed so large flyers would not plough through
  braced high-charge-defence infantry. Measured per model (`docs/HISTORY.md` SMALLFLYER-1121): with D31's braced-line
  rule every large flyer stops around the braced block's centre with or without the cut (star dragon, feral manticore,
  griffon knights, royal hippogryph knights against braced spearmen and halberdiers); vanilla's own jump attack
  carries the star dragon 12-14 m past the centre. Against swordsmen the cut kept the star dragon's impact below
  vanilla (5.2% vs 9.2% in 3 s); without it 7.1%.
- `MASS_FACTOR` becomes empty: no flyer's mass is changed. The braced-line rule (D31, `BRACE_MASS_K`) is what holds
  a braced line.

### D62 · The landed flyer is handed to melee when it has stopped, as vanilla cavalry; re-set the braced line (2026-11-21)

> Owner, 2026-11-21: 「马鹫、塔尔盖沃骑士这种质量级别的单位，应该要能够冲穿剑士（质量较低、低/无冲锋抗性的步兵）这种部队才合理。」
> Asked whether lowering the hand-off is principled: 「改这个符合我们的设计理念吗？是从原理出发改的吗？」 Then chose: hand-off as vanilla
> cavalry (about 0.5 m/s), and re-set the braced-line multiplier under it.

- The dive caves hand a landed flyer back to the engine's engage / stop below `SKIP_SPEED` (2.0 m/s, `dive_cave_asm.py`), a value
  taken from the td_skip test cave, never checked against vanilla. Vanilla cavalry (`docs/HISTORY.md` AIR-DIVE-CONTINUOUS-W1, 12 runs)
  is pushed to about 0.5 m/s by the bodies in front and only then engages (0.4-0.8 s later). At 2.0 the 2000-2300 mass flyers were
  handed over while still moving (PLOUGH-1121).
- `SKIP_SPEED` becomes 0.5. The braced-line multiplier k (D31 / D33, 2.0, tuned under 2.0) is measured again under 0.5 and set so a
  braced line holds the large flyers as it did; the multiplayer tag changes with the shipped caves' behaviour.

### D63 · A braced line holds by mass, speed and the engine's own charge defence; no multiplier or size discount of ours (2026-11-22)

> Owner, 2026-11-22: 「从原理和引擎角度出发，走最合理的方案，用第一性原理搭建框架，而不是遇到问题才去解决它，不要穷举。」
> 「枪阵再强，挡住巨龙冲锋合理吗？……这游戏这么多高冲锋抗性的部队，难道一个个试吗？质量、速度、冲锋抗性，这些才是关键。」

- The engine already gives every standing, formed soldier a brace multiplier on its mass in the pair solver (ranks behind and
  the approach angle; x2 with `charge_defense` / `charge_defense_vs_large`; clamped at 10): Empire swordsmen 2.3, spearmen 5.4.
  D31's k multiplied that by one fixed number for every soldier, swordsmen included; at k 4 (D62) swordsmen weighed 914 and held
  the griffon knights and the manticore (median 0.5 m and 1 m past the centre, `docs/HISTORY.md` BRACE-MASS-1122).
- The engine's size-tier share (a large body takes 0.2 / 0.1 of the correction against a small one) is by size class, not mass.
- `BRACE_MASS_K` becomes 1.0 and `BRACE_SHARE_MIN` 1.0: against a braced body a landed flyer exchanges momentum by mass alone,
  the braced mass being the engine's own. One battle, no tuning: swordsmen ploughed by every flyer tested; braced spearmen and
  halberdiers hold the 1700 mass flyers and are ploughed by the star dragon. The MCT sliders stay (k 1-10, s* 0-1).
- `SKIP_SPEED` 0.5 (D62) stays. The multiplayer tag stays FLYDIVE7: no build with D62 was released.

### D64 · A braced soldier resists a dive once, with its braced mass; a landed flyer held below its own walk speed fights (2026-11-22)

> Owner, 2026-11-22, after playing D63: 「现在冲锋抗性是不是有点太强了？……巨龙冲不穿长矛兵……冲进去之后很粘脚（慢慢往前动，也不冲也不平A）、
> 高级飞行巨兽也冲不穿长矛兵。对剑士则正常。如果是那种高级的、冲锋抗性很高很高的部队，比如神选长戟，那我可以理解……
> 设计理念还是和先前一样，从引擎、物理、原理出发，走第一性原理，而不是穷举/打补丁。」
> Shown the reference battle and the two causes below, he chose 「两条都改」.

- Reference battle `rel_ref` (released pack, 16 lanes, `docs/HISTORY.md` BRACE-ONCE-1122): vanilla ground monsters of the same
  mass do not plough braced spearmen either. War mammoth 6000: −0.2 to 7.5 m past the centre; carnosaur 4000: 2.5-3 m; both
  stop within about 1 s of contact and fight (state 55). Against swordsmen the same (7.6 m, 3.4 m). The star dragon against
  braced spearmen instead crawls at about 1 m/s for 10 s (6-13 m), in state 30 / 33, attacking nothing; the dive caves held
  off 6516 melee engages in that battle.
- Cause 1: the pair solver runs every step for a pair in contact (`dive_brace_asm.py`: the pair is marked for this step), and
  D63's braced mass with the flyer's full share is applied on every one of those steps. A braced soldier is set back in its
  place by its formation, so it takes momentum from the flyer for as long as they touch: a brake that never runs out, not a
  collision. The cost of a collision is one exchange per soldier hit.
- Cause 2: the caves hand a landed flyer to the engine only below `SKIP_SPEED` 0.5 m/s (D62, vanilla cavalry's measured stop).
  A heavy flyer's legs against that brake hold it near 1 m/s, so it is never handed over.
- The rule: each braced soldier resists a given landed flyer once, at their first contact, with its braced mass (D63: mass,
  the engine's own brace, no multiplier, no size discount); after that the pair is the engine's own contact (its size-tier
  share). The dive's momentum is spent on the soldiers it meets.
- The hand-off: a landed flyer slower than its own walk speed (`battle_entities.walk_speed` of the flight entity, the unit's
  own number) is held, and goes to the engine's engage / stop as vanilla. This replaces the fixed 0.5 m/s.
- Expected from the same formula (to be measured, not tuned): the star dragon (5900, 15 m/s) needs about 17 braced spearmen
  (braced mass 543) to stop and meets about 12 crossing the block, so it ploughs them; Chosen halberds hold it within a few
  ranks; swordsmen are ploughed; nothing crawls.
- The multiplayer tag changes: FLYDIVE7 → FLYDIVE8 (FLYDIVE7 is released).

### D65 · Nothing stays in the temporary folder; a finished task is merged, pushed and its lane deleted (2026-11-22)

> Owner, 2026-11-22, after CLEANUP-1122: 「临时目录不要留东西。所有东西并进主目录后临时目录直接清掉。以后一直这样，我在nccl那个会话也说了，
> 以后本机所有仓库，任务做完就完全合并并清掉worktree临时目录。你这里做完任务随时推送GitHub，保持同步。」

- When a task is done: its work is merged into `main`, the worktree and its whole folder under `D:/Projects/.worktrees/wh3-flyer-dive/`
  are deleted, and the merged branch is deleted. `.worktrees/wh3-flyer-dive/` is empty between tasks.
- What later work needs (the upload tool, the emulator's Python, rollback packs, Workshop media, probe scripts) lives in the repo folder:
  scripts are committed, binaries and private data sit in the git-ignored `.local/`.
- Pushing `main` to GitHub no longer needs a go-ahead each time: push whenever a task is done, so GitHub matches this machine.
  This replaces D6's per-push go-ahead for GitHub only. Workshop uploads, Workshop page changes, new items or repositories and
  comment replies are still asked each time (D6).

### D66 · A landed flyer's charge ends when it stops slowing down (2026-11-22)

> Owner, 2026-11-22, after playing D64 with a zombie dragon: 「龙（我刚刚用的僵尸龙）还是粘脚，而且打剑士都粘脚，那种想冲穿但是一直在向前蠕动的感觉。
> 而且还是没冲穿长戟兵。它好像一直在尝试往前走走出去，也不是我们以前的那种“冲阵”的效果。」

- His own battle (`flyer_dive.txt`, 14:19-14:22): the caves held off the engine's melee engage 615 times.
- Measured (battle `crawl1`, position recorder every 100 ms, `docs/HISTORY.md` CRAWL-1122): after touchdown the engine keeps
  driving the flyer on its charge order toward the through-goal (`dv_through`) at up to its flying charge speed. Against
  halberdiers the zombie dragon (walk 3.0 m/s) crawls at 4.4-5.3 m/s for 2-3 s, then runs out the far side 20-30 m deep;
  against swordsmen it slows to 7 m/s, speeds up again to 13-14 m/s, runs through the unit and back, engage 0 throughout.
  D64's hand-off (below the flyer's walk speed) is never reached while the engine drives it, so the hold never ends.
- Cause: the hold tests the flyer's speed, and that speed is the dive's momentum plus the engine's drive. Bodies can only
  slow a flyer; a landed flyer that is not slowing (or is speeding up) is being driven, and the dive's momentum is spent.
  The engine has no coasting: without its drive it brakes the flyer within 0.1-0.3 s (the `dv_keep` reading), so the
  drive cannot simply be switched off.
- The rule (maintainer's route under the owner's first-principles directive, not a new owner ruling): from its first hold
  on the ground a landed flyer keeps the hold only while it is still slowing down. The lowest planar speed since the first
  hold is kept per slide entry; once the speed is more than `SLIDE_GAIN` above it, the slide ends for good (as past
  `SLIDE_RELEASE_M`) and the engine's own engage / stop take over. D64's walk-speed floor and the 20 m window stay.
- The multiplayer tag changes: FLYDIVE8 -> FLYDIVE9 (FLYDIVE8 is released).
- Addendum (battles `crawl4`, `crawl5`, same day): the rule above fixed the crawl against upright bodies (melee engages held off
  615 -> 38; the dragon engages 1-2 s after touchdown, 1-6 m deep), but against swordsmen the dragon knocks over the engine
  asks nothing: no engage, no stop, no hold call for 2.5 s, so the slowing test never ran. The flyer stayed in flight movement
  (+0x710 = 4, because `dv_keep` held the one stop-flight call of its touchdown) and the drive took it from 8 to 13 m/s and
  about 30 m on. The per-model flight update runs on every tick for every flyer (battle `crawl5`: 494 of 494 ticks, no gap).
  So the test runs every tick: right after the engine's per-tick executor 0x143050114 has updated a model (its call to
  0x143053bd4 at 0x14305026c), a model on the ground, still in flight movement, with an entry in the slide table (held or
  ended) is given the engine's own stop-flight call (the wrapper 0x14308b420, `dv_keep`'s site). `dv_keep` answers it as it
  answers the engine: held while the dive's momentum lasts (fast, still slowing, inside 20 m), otherwise the engine ends the
  flight and the flyer is an ordinary ground unit. Nothing is decided anew; the call the touchdown made once is now asked
  again each tick until the slide is over. Counted (flights ended). FLYDIVE9 is not released, so the tag stays.
- Addendum 2 (battle `spent1`, same day, owner: 「你直接跑，不用管机器」): with the per-tick ask the run-off was gone (dragons
  against swordsmen 29-33 m past the target centre before, 1-5 m now), but the dragons stopped short: the slide ended
  0.6-1.2 s after touchdown at 7-8 m/s because the speed had risen 0.5 m/s above its lowest (zombie dragon lane 2:
  lowest 7.3, then 7.9). A rise only says the engine's drive outweighed the braking for a tick; the dive still had
  most of its momentum. The rule is corrected: while the slide holds, the engine's drive may not add speed. After each
  per-model update (`dv_spent`) a held flyer faster than its lowest speed since the first hold is set back to that
  speed (planar velocity +0xe0 / +0xe8 and scalar speed +0x1c8 scaled together, direction kept; counted), so only the
  bodies it hits slow it. The slide ends, as before, below the flyer's walk speed (D64) or past `SLIDE_RELEASE_M`; the
  speed-rise end stays only as a backstop. The depth is then the engine's collision exchange alone.

### D67 · A flying unit's order survives the end of its melee interrupt (2026-11-22)

> Owner, 2026-11-22: 「多模组飞行部队，有兵模在地面上时，已经起飞的部分兵模还是会被拉回（我观察了一下，好像是在“状态变化”的时候最明显，
> 比如有新的兵模阵亡、起飞、攻击、受攻击等等）并中断指令。」

- Measured (battles `pull1`, `pull2`; recorder with the call tracer, `docs/HISTORY.md` CRAWL-1122): under a move order, with most of
  the unit still held on the ground, the order left the queue early twice in each battle (harpies against ogres and against
  halberdiers). Each time the queue was emptied by the engine's clear-all-orders 0x143025d14 called at 0x14302f44b.
- Static read: 0x14302f44b lies in 0x14302f300, reached only through the handler table row of `MELEE_INTERRUPT_STATE`
  (0x14394f868; thunk 0x14302ecc8). On leaving that state the engine looks at the unit's current order: one that answers its
  vtable +0x100 (attack orders do) is put back; any other (a move order), or an empty queue, makes it clear every order. A
  flying unit with models held in melee enters the state; when a model dies, lifts off or is struck the state changes, the
  move order is wiped, the unit has no order, and its airborne models go back into formation around the ones on the ground
  -- the pull-back and the lost order the owner sees. D23's cave (the per-model charge command) never sees this path.
- The rule (maintainer's route under the owner's report): with the take-off rule on, for a unit that has living flight
  entities (unit +0x184 > 0) and an order in its queue, that clear is replaced by the engine's own restart of the queue's
  head order 0x14304e030 (the call D44's `pin_repick` makes). Ground units, an empty queue and mode 0 are untouched.
- The multiplayer tag changes: FLYPIN11 -> FLYPIN12.
- Owner, 2026-11-22, on the two open points: 「两件都修好再一起给」 (no test pack until D66 and D67 both work in game); and on how far a
  dragon at full speed should go through swordsmen: 「跟我想要什么没关系。还是那句话，第一性原理。按照游戏引擎，这个质量和速度冲到哪合理？」
  The depth is whatever the engine's own physics gives for that mass and speed once the dive's momentum is spent; it is not a
  tuning choice.

### D68 · A braced soldier struck hard enough by a heavy flyer is knocked down, as an unbraced one is (2026-11-22)

> Owner, 2026-11-22, after battle `spent4` (dragons through swordsmen; into halberdiers 9.5-11.6 m, the dive spent near walk
> speed): 「龙就应该能够冲穿长戟这种低质量步兵啊？」「有没有办法让大型和极大型的飞行单位的冲阵能力加强呢？」 Shown two physical
> routes (the flyer's legs at its ground run speed; a braced soldier knocked down by a heavy impact), he chose 「撞倒架矛兵」.

- Why swordsmen are ploughed and halberdiers are not: a swordsman struck by a dragon falls and stops being an obstacle; a braced
  soldier gives its one exchange (D64) and stays upright in the way. A man bracing a spear withstands a bounded force; a body
  far heavier and fast enough exceeds it.
- The rule: the engine's own knock-down decision is applied to a braced soldier struck by a landed diving flyer as it is to an
  unbraced one: the brace still adds its mass to the exchange (D63 / D64), but it no longer exempts the soldier from being
  knocked down. Light flyers that do not knock an unbraced soldier down do not knock a braced one down either. No multiplier,
  no size or unit-type list.
- Measured, before any code (battles `knock1`, `knock2`; per-soldier tracks of the soldiers within 6 m of each dragon): there is
  no such exemption. Swordsmen and halberdiers both carry the brace bit (46-50 of ~50 each), and are knocked away (state 137)
  and staggered (state 42) at the same rates (137: 8 / 11 swordsmen, 9 / 16 halberdiers; 42: 27-37 each). The difference is
  how far they are thrown: swordsmen 2.3-3.8 m, halberdiers 1.0-1.3 m, the braced mass at work (the engine's brace multiplier,
  D63). The route above is withdrawn; the depth is set by the masses.
- Owner, shown that and the estimates (soldiers a dive gets through before it is down to walk speed, per-soldier momentum
  exchange with braced mass 540: very large 5000 -> 15, x1.5 -> 22, x2 -> 29; large 1700 -> 6, x1.25 -> 7, x1.5 -> 8; speed
  14 -> 20 m/s only 15 -> 18), asked 「要不要按体型加强质量？」, then chose 「按体型加质量」 at 「大x1.25，极大x1.5」.
  This revises D61 (vanilla mass) and D63's 'no multiplier of ours' for the flyer's own mass, on the owner's ruling.
- The rule: a flyer's body mass is its installed mass x `MASS_FACTOR` by its body size (large 1.25, very large 1.5), through
  the existing machinery (`air_dive_rules.mass_factor`, the flight entity rows). The collision attack stays sized on the
  installed mass (`uncut_mass`), so impact damage is unchanged; the heavier body changes the momentum exchange. The celestial
  lion's size override (ruled 2026-11-15 for the cut, because x0.75 slowed it too much) is dropped: it follows its own body
  size. Flying war machines and chariots keep their mass (`MASS_CUT_MACHINES`, the existing ruling), pending the owner.

### D69 · A landed flyer's slide lasts while it is hitting bodies; 0.5 s in the clear hands it to the engine's brake (2026-11-22)

> Owner, 2026-11-22, after battle `mass1` (D68's masses: both dragons through braced halberdiers 4/4, 17-20 m; then coasting at
> 5.2-5.8 m/s to `SLIDE_RELEASE_M`): asked for 「更优雅的方案」 than stopping at a distance; shown "slide while it is hitting
> bodies, hand over after a spell with no contact", he set the spell: 「0.5秒吧？」.

- A dive ploughs by hitting bodies. While the landed flyer is in contact with enemy bodies (the engine's own pair solver, the
  step where `dv_brace` sits), the slide holds as before (D66: no drive, only the bodies slow it; D64: below walk speed it
  fights). After `CLEAR_S` 0.5 s with no contact the slide ends for good and the engine's own stop / engage take over (its
  deceleration stops it within 0.5-1.5 m from about 5.5 m/s). `SLIDE_RELEASE_M` stays only as a safety bound.
- Why 0.5 s: it must be longer than the gaps inside a formation (between ranks, past a knocked-down soldier), or the slide
  ends half-way through; every 0.1 s more is about 0.55 m more slide at 5.5 m/s. The longest gap inside a block is measured
  in the first battle with the rule, against this value.
- Measured (battle `clear1`): the pair solver's step runs for every body near the flyer, not only for bodies it hits. The
  contact mark stayed set on every tick, 12 m past the block's back rank too (zombie dragon lane 1: miss count 1 from touchdown
  to the 20 m bound, speed flat at 5.4-6.0 m/s from 6.4 m on), so "in the solver" is not "hitting". The slide ended at
  `SLIDE_RELEASE_M` in every lane, as before (`slides ended in the clear 0`).
- So a hit is what it does to the flyer: since D66's cap the engine's drive cannot raise a landed flyer's speed, and only the
  bodies it hits can lower it. A tick counts as a hit when the flyer's planar speed after the per-model update is below its
  slide's lowest so far; the 0.5 s (`CLEAR_TICKS` ticks, counted from the first hit) run without one ends the slide. The same
  rule ends a slide held at a standstill inside a braced block (the drive matching the bodies, nothing slowing it any more:
  the crawl of D66). The contact mark in `dv_brace` is removed.
- Battle `clear2` (the speed rule): the rule fired (10 slides), but inside braced halberdiers too: after the front rank the
  dragons crossed the block at 4.5-5 m/s with nothing lowering their speed (each braced soldier resists once, D64), so the
  0.5 s ran out 2.8-7.8 m past the centre. Neither "a body nearby" nor "slowed this tick" is "in the clear".
- Owner, 2026-11-22: 「算了，太复杂了。我建议还是按引擎来，由动量决定，能撞多远撞多远。如果撞穿了就参考原版的战车，掉头回来打就行了。」
  D69 is withdrawn (its code removed): the slide is D66's (no drive, only the bodies slow it, below walk speed it fights) with
  D68's masses, bounded by `SLIDE_RELEASE_M`; past that bound the engine's own engage takes over and the flyer turns back to
  fight, as a ground chariot that has charged through (battle `mass1`: through 4/4, stopped at 16-17 m, melee 3.5-4.3 s).
- Owner, 2026-11-22, on how D68's raise relates to D63 (his questions: 「为什么以前质量下调了，部队还是能冲穿，现在部队质量必须增加才行」):
  shown that the old dives went through because the engine drove the landed flyer at its flying charge speed and the
  engine's size-tier share let a dragon take 10% of a collision against a soldier (1.3% speed per braced soldier), and that
  D63 set the flyer's share against braced bodies to 100% (12.7% per soldier), he ruled for D70 below.

### D70 · Flyers by the engine's own physics; charge resistance is what strengthens a braced line (2026-11-22)

> Owner, 2026-11-22: 「那不加质量，把100%下调呢？我的想法是，飞行巨兽冲步兵，全部以第一性原理出发，按照游戏引擎的动量计算能冲多远，
> 以及冲击伤害打多高。步兵这边，我们增加冲锋抗性的效果，让高冲锋抗性的部队能够更有效的挡住飞行部队的冲锋。但是如果是巨龙这种高质量冲矛兵
> 这种“能挡住普通飞行部队冲锋”的低级抵冲部队，那应该是能够冲穿的，而且这个冲穿是游戏引擎计算出的。」

- The flyer side is the engine's: installed mass (D68's raise withdrawn, `MASS_FACTOR` empty again, as D61), and the
  engine's own size-tier share in the pair solver (`BRACE_SHARE_MIN` 0: the cave keeps max(the engine's share, 0)). Depth and
  impact damage follow from mass and speed through the engine's momentum exchange. D66's cap (no drive during the slide) and
  D64 (each braced soldier resists once; below walk speed it fights) stay.
- The infantry side is where the mod acts: `BRACE_MASS_K` multiplies the engine's own braced mass, which already grows with
  the soldier's charge defence (x2 with `charge_defense` / `charge_defense_vs_large`, clamped at 10, D63), so higher charge
  defence holds more. The test: low-tier anti-charge infantry (spearmen) hold ordinary flyers (pegasus, griffon) and are
  ploughed by dragons; k is chosen from measured battles at a few values and shown to the owner before it ships.
- Measured (battles `k1`, `k3`, `k6`; zombie dragon, griffon knights, pegasus knights against spearmen, halberdiers and Chosen
  halberds; depth past the target's centre, m): zombie dragon through every block at every k (spearmen 21.0 / 18.9 / 19.5,
  halberdiers 24.6 / 18.3 / 18.3, Chosen 21.0 / 15.9 / 16.2, ending at `SLIDE_RELEASE_M`); griffon knights against spearmen
  17-23 / 12-17 / 0-12, against Chosen 11-15 / 2-7 / 2-9; pegasus knights held at 0-5 against spearmen and halberdiers at
  every k. Owner, shown the three: 「4」. `BRACE_MASS_K` 4.0 (the MCT slider keeps 1-10).

### D67 addendum 2 · The order losses left after `pin_resume` are routs; the landings left are the attack itself (2026-11-23)

> Owner, 2026-11-23, on the test scenario: 「你不能开防御模式，得让长戟兵追着空军打，不然粘不住。」 Guard mode was already off in
> every run (`guard_setup ... target_defend=off`); the targets were ordered once and then held. The cycle scenario now takes
> `target_chase=1`: the target is ordered at its flyer at every attack and every move-away order.

- Measured (battles `pull5`-`pull13`, recorder with the call tracer; `docs/HISTORY.md` CRAWL-1122b): every order lost after D67's
  `pin_resume` is a rout. On that tick the unit's mode state machine (unit +0x3c78, state pointer +0x08 into the table at
  0x143d2b4e0) goes from state 3 (its per-tick update 0x14304f868 runs the order queue) to state 1, entered when
  0x14303bd08(unit +0x3b30) turns true; the move order restarts (its update count, order +0x24, back to 1), its start
  0x143032280 stops every controller through 0x14301ef14 -> 0x14301ed64, and the move segment ends at once because no
  controller is busy. Battle `pull13` read `is_routing()` (CA's lib_battle_manager.lua uses it) in the same sample as the
  state change, both times (harpies at 37 % and 36 % hit points); after it the unit takes no order. That is the engine's rout.
- The airborne models landed after an order was given (0-3 a battle with chasing targets) all come from 0x143050dc1, the
  landing toward the attack target in 0x143050d74 (target on the ground -> land), within 1.5 s of an attack order, and the
  attack order stays queued: the attack being carried out, not a pull-back into formation.
- Nothing changes in the mod for this; `pin_resume` (FLYPIN12) stands. The recorder keeps the rout state (F lines) so a rout
  is never counted as a pull-back again.

### D71 · A diving flyer lands with the speed it dived at; only bodies slow it after (2026-11-23)

> Owner, 2026-11-23, after playing the k 4 pack by hand: 「飞龙冲长矛、长戟还是有点粘脚，要不要把之前那个系数k改成默认3？」 and on what
> it looks like: 「落地冲锋的过程中速度慢，感觉像拖着往前走。比之前好一些，但还是有点。」 Shown the measurement below, he chose
> 「落地保留俯冲速度」.

- Measured (battle `k4`, recorder P lines, planar speed +0x1c8 every 0.1 s): zombie dragons dive at 14.0 m/s (`FLYER_CHARGE_SPEEDS`
  14.0); on the first tick on the ground they read 8.8-9.4 m/s, before the slide's first hold; then 9 -> 7.0 through spearmen and
  halberdiers and 9.4 -> 3.7 through Chosen halberds. The installed zombie dragon has `charge_speed` 9.0 (ground) and the
  entity holds 9.0 at +0x394 (14.0 at +0x180 / +0x1b8 / +0x1c0 / +0x3fc). Correction, same day: the first-tick speed depends
  on k (battles `k1` / `k3` / `k4` / `k6`: 10.0 / 9.3 / 9.1 / 8.7 m/s), so part of the cut is the front rank's momentum
  exchange; at k 1 it still loses 4 m/s, more than the solver's share gives for the bodies within reach (`knock2`: nearest
  soldier 3.6-4.7 m at touchdown). Battle `land1` (dives onto a lone general, nothing else within reach; ground track from
  the positions every 0.1 s): zombie dragon 13.0-14.0 m/s in the air -> 10.0 on the first tick down and 10-11 after; star
  dragon 14.0 -> 11.0. The landing itself takes about 0.71 of the speed (9.9 / 14.0, 10.7 / 15.0 on the speed field), with
  no body to hit; the front rank's exchange comes on top (zombie dragon into spearmen 14.0 -> 9.1 -> 6.9, into swordsmen
  -> 10.1).
- Rule: the landed dive keeps the planar speed it had in the air when it touches down; from there only the engine's
  momentum exchange with bodies slows it (D66: no drive during the slide; D70: engine mass and shares, braced mass x k). k
  stays 4. Where the engine cuts the speed at touchdown is found by probe before anything is changed.
- Where (battles `land2`-`land4`, each one variable against `land1`): not the two 0.75 loads at 0x1430514a4 / 0x143051663
  (patched to 1.0: no change), not the speed write 0x143107950 (it projects the velocity on the facing and matches the
  ground track: the velocity itself is cut), not `DECELERATION` 30 (vanilla 10 in the pack: no change). The landed dive
  is a ground charger whose flight update pulls its planar velocity to the ground charge target: entity +0x394
  (`charge_speed`, 9.0 / 9.5) x +0x274 (1.15 zombie dragon, 1.20 star dragon) = 10.4 / 11.2, read on free ground.
- How (`dv_spent`, the cave already around the per-model flight update): before the update, a held slide's lowest
  becomes min(lowest, the planar speed) -- since the last tick only the pair solver has touched the velocity; after it,
  the held model's planar velocity is set to that lowest, raised as well as lowered (direction kept), and the four speed
  copies to it. So nothing but bodies lowers a slide, and the ground charge target cannot. The slide still ends at
  `SLIDE_RELEASE_M` or below the walk speed (D64) and the engine takes over. On open ground a dragon now slides at its
  dive speed up to `SLIDE_RELEASE_M`. FLYDIVE9 is not released, so the tag stays.
- Battle `land5` (dv_spent alone): no change -- the speed copies dv_spent set (9.92) were read back 10.2, 10.4 on the next
  samples. The pull is not in the flight update but in the per-entity movement update 0x143107624, whose velocity
  integrator 0x14314e560 runs after dv_spent. Added `dv_glide` at 0x14310776a (the first read of the velocity after that
  integrator, `movss xmm10, [rbx+0xe0]`): for a held slide the planar velocity is set to the slot's lowest there, before
  the engine works the speed fields out of it (counted at `GLIDED_AT`). dv_spent's pre-update step still lowers the
  lowest only by what happened since the last tick.
- Battle `land6` (dv_spent + dv_glide): the dive speed is kept (zombie dragons 13-14 m/s through the slide), but braced
  lines no longer slow it: depth past the target centre into spearmen 23.4 m (17.4 in `land1`), about the same as onto
  a lone general (28.8). Battle `integ1` (trace sites at the integrator's entry 0x14314e560 and after its call
  0x143107709, every tick of each landed dragon): the bodies' exchange arrives inside the integrator (+0x120 / +0x124
  is the momentum taken off since the last tick; into swordsmen 7833 -> the velocity out 12.74 m/s from 14.0), and
  dv_glide then set it back to the lowest, so the lowest never fell. The drive pulls only on the touchdown tick: there
  the integrator's drive momentum (+0x118 / +0x11c) is mass x 10.4 (zombie dragon, 0.71 of the dive speed); on every
  later held tick it is mass x the held speed (the speed copies dv_spent sets), so the integrator adds no pull.
  Correction: dv_glide takes away only the drive's pull, and keeps what the bodies took: with L the slot's lowest,
  s the planar speed out of the integrator and t = |drive momentum| / mass (+0xb4), the new lowest is
  min(L, s + max(0, L - t)), stored in the slot, and the velocity is scaled to it (a mass that is not above 0: L, as
  before).

### D72 · The per-tick dive rules end with the dive: a flyer that has landed once can take off and charge again (2026-11-28)

> Two players on the Workshop page, after the 2026-11-23 update. KCrazyZ, 2026-11-25: 「在使用妙影巨龙形态时，会出现进攻一只兵牌后，
> 该兵牌军队撤退，然后与其他军队作战（前往）时，动作会一卡一卡的。」 夜凡, 2026-11-28, with only this mod and memreader Plus
> enabled: "When a flying unit lands and charges for the first time, it works fine. But if they get pulled away by the enemy
> or I manually pull them back, and then turn around to charge again, they will stutter and be unable to approach the
> enemy." The owner, relayed the same day: read the comments, test and fix what they report.

- Read in the code (`dive_cave_asm.py`), before any battle: a flyer's slide entry is claimed at its first hold on the
  ground and leaves the table only when the flyer charges again IN THE AIR (`dv_through`, `_window_clear`). The three
  per-tick steps of D66 / D71 (`dv_spent` before and after the flight update, `dv_glide`) take "on the ground (+0x104 0),
  in flight movement (+0x710 not 0), with an entry" for a landed dive. That state is not only a landed dive: a flyer
  on the ground that is ordered away or onto a far target is in flight movement +0x710 = 4 for 2.7-14.8 s before it
  leaves the ground (measured 2026-11-12, `docs/HISTORY.md` §C11 AIR-DIVE-W16, 「起飞卡在哪」, 5 battles x 4 lanes). So after its first dive, every
  tick of every later take-off: an ended entry gets the stop-flight call (the flight movement is ended, the engine asks
  for it again, the next tick ends it again); a held entry has its velocity set to the old slide's lowest speed, which
  the step before the update lowers to the speed of a standing flyer. The flyer cannot leave the ground, so it never
  charges in the air again and the entry is never cleared. The hold caves before D66 only answered calls the engine
  made; nothing ran on its own every tick, which is why this came with the 2026-11-23 update.
- The rule (maintainer's route under the players' report, not a new owner ruling): the per-tick steps belong to one
  landed dive. A slide entry carries a second mark, "over" (bit 1 of its key), set by `dv_spent` when it finds the
  entry's model on the ground out of flight movement -- right after the stop it asked for has run, or on a later tick
  when the engine ended the flight some other way -- and no faster than max(the skip speed, its walk speed), the bound
  `dv_keep` already uses for a slide. An entry that is over is left alone by `dv_spent` (no lowering, no
  cap, no stop-flight call) and by `dv_glide`. Nothing else changes: the hold caves and `dv_brace` read the entry as
  before (held or released), and `dv_through` clears it at the next charge in the air, so the next dive is a new slide.
- Why "no faster than its walk speed" (added the same day, after the first battles): the first form marked the entry
  over at the first stop. The D66 addendum was made for a flyer the engine puts back into flight movement while it is
  still fast; the first form no longer stopped that flyer after its first stop. With the bound, nothing changes while
  the flyer is fast -- the stops are asked as in the 2026-11-23 release -- and the per-tick steps end once it has been
  slow on the ground, which every landed flyer is before it takes off again. Both forms reached every target in the
  game (battles rchg_fix, rchg2_fix); the second is the one that leaves the release's dive untouched by construction.
- A wrong reading, corrected the same day: after rchg_live (the release: a feral manticore braked 8.7, 5.3, 2.2, 0 m/s
  at the end of its slide) and rchg_fix (the first form: it ran on about 10 m at 10 m/s), the run-on was put down to
  the first form. Battle rchg2_live, the release again with the slide entries read: the manticore ran on 12 m at
  10 m/s there too, out of flight movement the whole way, its entry released. Braking at once or running on as a
  ground mover is the engine's choice after the release, in the release itself; neither form of this rule causes or
  prevents it. Numbers: `docs/HISTORY.md` RECHARGE-1128.
- The multiplayer tag changes: FLYDIVE9 -> FLYDIV10 (FLYDIVE9 is released).
- Not changed here, noted for the owner: the hold caves and `dv_brace` also take "on the ground, in flight movement" for
  a landed dive (shipped 2026-11-14 / 2026-11-20, no report against them). They only answer the engine's own calls and
  contacts while the flyer is faster than its walk speed inside the 20 m window, or touching a braced soldier.

### D73 · Circling past a single-entity target is left alone; the Celestial General's flying mounts are reproduced first (2026-11-30)

> Two players on the Workshop page after the 2026-11-28 update. 天赐, 2026-11-29: 「打单体有点问题，经常飞过去绕一圈砸地」.
> VEZNAN Ganlanodel, 2026-11-30: 「昊天将军的第三还是第四个坐骑会失去地上冲锋的能力 然后一直在天上飞和试图落地 几乎无法追逃 …
> 大概一周前出现此情况」. Owner, 2026-11-30: 「打单体那个，我觉得应该就是转向能力的问题，而且这个有可能是游戏本身的设计，改了反而像是
> 作弊，没必要死磕。另外一个问题看看能不能复刻」.

- Flying past a single-entity target and circling back is not changed: the owner reads it as the flyer's turning
  ability, likely the game's own design; changing it would read as a cheat.
- The Celestial General report is reproduced in the game before any change. His mounts in order (installed
  `land_units`): on foot, Cathayan horse, jade longma (`wh3_main_cth_mnt_jade_longma_hero` -> entity
  `wh_main_flying_pegasus_hero_blood`, fly speed 10.5), celestial lion (`wh3_dlc24_cth_mnt_celestial_lion` -> entity
  `wh3_dlc24_cth_mon_celestial_lion`, fly speed 8.5); the 3rd and 4th both fly and both are covered by the dive rules.
  If it reproduces, the cause is found with probes; if it does not, that is reported and nothing is changed.

### D74 · Both Workshop titles start with "Renyi's" / 「Renyi的」; covers unchanged (2026-12-01)

> Owner, 2026-12-01, relayed by the Better Retreat session: 「标题前面也加个“Renyi's/Renyi的”。另外，har和飞行俯冲mod也这么改。」,
> 「飞行俯冲的封面图不用改，只用改标题就行。」, 「我飞行俯冲和har都各开了一个session，让他们把该改的改好。按顺序一个个来改。」

- The English title of each item gets the prefix `Renyi's `, the Simplified Chinese title the prefix `Renyi的`; the
  rest of each title, the descriptions and the images stay as they are. This replaces D20's "the titles keep the
  old name". Both live items: main 3840651516 and SFO submod 3843730179 (`workshop/README.md`).
- Order across the owner's mods: Better Retreat, then HAR, then this one; nothing goes online here before the
  "flyer go" message. Changing the live page still needs the owner's consent in this session (D6).
- Asked in this session who changes the four titles: 「首先，中文实际上是有接口的。HAR就用过。你需要更新一下。其次，我来改，你把要改的发给我。」
  The owner changes all four; the session hands over the texts and reads the pages back afterwards.
  After "flyer go" the owner said 「你来改吧」 (2026-12-01): consent for the session to change these four titles, this once (D6).
- Correction to D22: a language slot other than the default can be written by a tool. The HAR repo's
  `mod/tools/pipelines/workshop_ugc.py` calls `ISteamUGC::SetItemUpdateLanguage("schinese")` before `SetItemTitle` /
  `SetItemDescription`; its `docs/HISTORY.md` records the Chinese title and description written that way and the
  English title read back untouched. Not run from this repo.
- Live titles read 2026-12-01, per language: the SFO submod's Simplified Chinese page shows the English title (its
  description there is Chinese); the other three matched `title.txt` before this change.

### D75 · If the dive now duplicates vanilla, everything except the charge becomes its own mod, "flying unit control improvements" (2026-12-08)

> Owner, 2026-12-08 afternoon, relayed by the coordinator: 「飞行俯冲如果和原版重复了，就把除了冲锋之外其他所有功能（落地、起飞、听指令不被拉回等等）单独做一个“飞行单位操作改进”mod。」
> The same message makes this repository's work a priority over the RETO main mod.

- Conditional: it applies once "the dive duplicates vanilla 9.0.6" is decided. That verdict is made by the in-game
  measurements and the pass/fail criterion written down beforehand in `docs/research/2026-12-08-patch-906.md` §G,
  not by impression.
- What stays with the charge, what goes to the control mod, and what is shared plumbing are sorted in the same
  report, §G. How it is built and published (same repo with a second pack or a new repo; reuse of Workshop item
  3840651516 or a new item; titles; the SFO submod 3843730179; what subscribers are told) are open owner decisions
  (§H). Nothing is decided by the session.

### D76 · The start check ignores pytest and pack builds of non-wh3 projects (2026-12-08)

> Owner, 2026-12-08 afternoon, relayed by the coordinator about the NCCL sessions (`D:/Projects/Claude-Code-Local`
> and its copies under `D:/Projects/.worktrees/Claude-Code-Local`): 「你直接并行，不用管NCCL。」

- `game_process.busy_refusal` counts a python heavy job (pytest / auto_test.py / build_pack) only when it belongs
  to wh3 mod work. A process whose executable path or command line names only non-wh3 project roots
  (`D:/Projects/<name>` or `D:/Projects/.worktrees/<name>`, `<name>` not starting with `wh3-`) is ignored.
- Still counted: a process that names any `wh3-` root, and a process that names no project root at all (system
  python with relative paths; it cannot be attributed, so it is not assumed foreign).
- Unchanged: the owner's game, other games, the heavy-job lock file, and fail-closed probes. Changed between runs
  (right after slot 2), never during one. Details: `docs/research/2026-12-08-patch-906.md` §N.

### D77 · The old mod stays full and is ported to 9.0.6; the control mod is a separate subset; pages link (2026-12-08)

Replaces the reading of D75 in `docs/research/2026-12-08-patch-906.md` §L that the charge leaves the old mod.

> Owner, about 14:36, answering the coordinator's questions (verbatim): 「旧的：保留仍有用的部分，包括冲锋抗性的适配等等，
> 以及我们的冲击伤害，同时对原版这次更新改动的部分进行适配。我严重怀疑原版没有我们现在的冲击伤害效果好，且冲穿效果应该不如
> 我们，毕竟我们是微调过的。文字说明的开头说明一下9.0.6的更新跟我们有点重复，然后写一下和9.0.6的重叠部分以及相比原版更优秀
> 的部分，其他不要动。文字改之前发给我看，然后给我看和现在的说明不同的地方。新的：把起飞、同时落地、不被拉回等操作上的改进单
> 独再做成一个模组，然后在两边的页面上互相关联一下。旧的模组那边这些功能也不要去掉，两者属于包含关系。」
>
> On the braced-line rule (brace stops and hurts a diving flyer): 「这就是我们做的比原版更好的地方」
>
> About 14:40–14:45: 「旧模组首页上记得加一句喷ca抄mod不要脸的话。太气人了。」 then 「以后所有mod，包括我们已经发布的mod，都要加
> 这段话做固定开头。怒喷ca不要脸乱抄mod恶心人。这以后就是我们的开场白。」

- **Old mod (item 3840651516)** stays a full mod on 9.0.6. The dive half is ported (the take-off half already is,
  FLYPIN13) with its impact damage, the braced-line rule and Charge Reflection, adapted to CA's three engine changes
  (report §C) and to CA's 9.0.6 data. CA's changed rows are not reverted, except columns our tuning deliberately
  sets; those are listed in the report.
- **New mod**: the control subset already built (take-off, landing together / bobbing fix, not pulled back, the
  rest of the control pack). The old mod contains everything the new one has (an inclusion, not a split).
  Working title, from the owner's earlier words: EN "Renyi's Flying Unit Control Improvements" / CN
  「Renyi的飞行单位操作改进」.
- **Pages**: the two pages link to each other. The old page gets a new opening paragraph only: that 9.0.6 overlaps
  ours a little, what overlaps, and what is better than vanilla; nothing else changes. The whole text and the list
  of differences from the live text go to the owner before anything is published. "Better than vanilla" is written
  only where a measurement supports it.
- **Fixed opening paragraph**, for every mod from now on, including published ones: the coordinator drafts the
  wording with the owner. The lane leaves a marked placeholder line at the very top of each page draft and does not
  write the wording.
- **Data-fix upload**: the owner skipped that question. A skip is not a yes: no data-fix upload.
- **Addendum, same afternoon (coordinator, wording decided by the owner): the fixed opening paragraph**, verbatim,
  as its own first paragraph followed by a blank line. English pages: "CA: copying modders' work into your patches
  without a word of credit is shameless and disgusting. Here's to your early bankruptcy." Chinese pages:
  「CA：一声不吭把模组作者的东西抄进官方补丁，不要脸，恶心人。祝早日倒闭。」 The coordinator adds it to the live pages of
  3840651516 and 3843730179 and saves each language slot before and after in
  `D:/Projects/.worktrees/wh3-reto/chain24/opening_line/`; this lane does not read the pages through the Steam client
  and syncs `workshop/flyer_dive*/en|zh/description.txt` to the live text once that change is done.
- **Label, twice changed the same day.** First the owner asked for a label in front of the paragraph:
  "[b]My standard opening:[/b] " / 「[b]固定开场白：[/b]」 (live 15:18). Then: 「开场白改成“日常祝福/My obligatory
  wishes”」, and for a less awkward English he picked "Obligatory greeting" in a choice question. Live now on both
  flyer items: "[b]Obligatory greeting:[/b] " (English) and 「[b]日常祝福：[/b]」 (Chinese), the sentence unchanged.
  Byte-exact live texts: `D:/Projects/.worktrees/wh3-reto/chain24/opening_line/relabel_work/<item>_<lang>_after.txt`.

### D78 · One launch per pack configuration in every test list (2026-12-08)

> Owner, relayed by the coordinator (verbatim): 「就不能把所有要测的放到一局里面，然后一起测完吗？？？非要一次一次的测那么多次
> 干啥？」

- Every in-game test list of this repo has one launch per pack configuration. Repeats are more lanes in the same battle,
  not more launches; a later phase (e.g. the cycle) runs in the same battle after the first part is measured
  (`phase2_<i>`).
- Two configurations share a launch only when it is shown that one cannot change the other's measured numbers (for
  packs: the files they share are byte-identical); otherwise they stay apart and the list says why.
- A battle is split only where a game limit forces it: 20 units per army, general included (`check_army` refuses
  more), map room inside the standard frame, battle length. The driver starts one battle per launch.
- Lanes stay separate in the judge: a failing lane voids no other and keeps its numbers; a lane reached by another
  lane's target (within 25 m of its flyer in the 8 s after touchdown) is reported as interference.
- The job-list test (`test_air_dive_autotest.py`, `test_slot_list_is_one_launch_per_pack_configuration`) holds the
  current slot list (`jobs_906e.txt`) to this shape; a new list is pointed at by that test. Report
  2026-12-08-patch-906 §S.
- Exception on record, 2026-12-08 (coordinator's decision): a second launch of the same pack configuration,
  `campaign906_all_r2`.
  - The first launch `campaign906_all` measured its campaign half, and that evidence stands.
  - Its battle half produced no evidence at all, because of the bench: the pre-battle panel was never clicked, and no
    battle loaded.
  - The live full mod has users waiting.
  - The re-run uses the fixed bench and runs after `campaign906_ctl`. It is not started if the battle step fails again
    in `campaign906_ctl`. Report §S12.
  - The owner's own yes, 2026-12-08 ~20:30, relayed by the coordinator (choice question): 「补跑」.
- Second exception on record, 2026-12-08 ~20:43 (coordinator's decision, under the owner's 「补跑」 for a launch whose
  evidence was lost to the bench): `campaign906_ctl_r2`, a second launch of the control pack configuration.
  - `campaign906_ctl`'s battle half passed.
  - Its campaign half is incomplete: the game rewrote `lua_mod_log.txt` when the battle loaded, and the driver copied
    the log only at the end, so the campaign's "allowed" and decision lines were lost.
  - Publication requires both launches to PASS on their own records, so a FAIL is not waved through.
  - Order: `campaign906_ctl_r2` first, then `campaign906_all_r2`. Report §S12.

### D79 · The control mod's first publication material (2026-12-08)

> Owner, 2026-12-08 ~20:30, relayed by the coordinator; all answers given through choice questions, recorded with his
> words.

| Item | Owner's answer |
|---|---|
| Control page, origin sentence | 「带 9.0.6 来由」 |
| Control page, English text | 「照此发」 |
| Control page, Chinese text | his own edit |
| Cover (newly drawn Pegasus Knights; Venice gpt-image-2-edit, $0.34; his approval of the route is in the coordinator's notes) | 「就用这张」 |

- The coordinator wrote the final files. The lane copies them byte for byte and does not edit them. Sizes and hashes
  are in report §S12, "Control release folder".
- Condition the coordinator gave the owner: the Steam side starts only after BOTH `campaign906_ctl` and
  `campaign906_all_r2` pass. The coordinator does that side: new item, pack + png, pages, cover, tags, key-values,
  memreader Plus as required item, public; then the flyer page change. The lane uploads nothing.
- Done 2026-12-08 20:57–20:58 by the coordinator, under the owner's approvals, once both launches had passed (18 of 18
  each). Control mod published as Workshop item 3853203773; the flyer page's placement A is live. `docs/HISTORY.md`
  CONTROLPUB-1208.
