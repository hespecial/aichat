# Phase 2.1 后端角色模块实现计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 实现角色列表和角色详情 API，以及头像静态资源服务

**Architecture:** 遵循现有 auth 模块的分层架构（API 定义 → Handler → Logic → Model），使用 goctl 生成代码，在入口文件配置静态文件服务

**Tech Stack:** Go 1.21+, Go-Zero 1.5.x, MySQL 8.0

---

## 文件结构

### 新增文件
- `server/api/character.api` - 角色 API 定义
- `server/model/character/characters_model.go` - 自定义 Model 方法
- `server/model/character/characters_model_gen.go` - goctl 生成的 CRUD
- `server/model/character/vars.go` - 错误变量
- `server/internal/handler/character/character_list_handler.go` - 列表处理器
- `server/internal/handler/character/character_detail_handler.go` - 详情处理器
- `server/internal/logic/character/character_list_logic.go` - 列表业务逻辑
- `server/internal/logic/character/character_detail_logic.go` - 详情业务逻辑
- `server/internal/types/character_types.go` - 类型定义（goctl 生成）

### 修改文件
- `deploy/sql/tables/characters.sql` - 添加 greeting 字段
- `deploy/sql/seeds/characters.sql` - 添加招呼语数据
- `server/common/errors/errors.go` - 添加角色错误码
- `server/internal/svc/service_context.go` - 注册 CharactersModel
- `server/internal/handler/routes.go` - 注册角色路由和静态文件服务

---

## Task 1: 修改数据库表结构

**Files:**
- Modify: `deploy/sql/tables/characters.sql`

- [ ] **Step 1: 更新 characters.sql 添加 greeting 字段**

```sql
-- 角色表
CREATE TABLE IF NOT EXISTS characters (
    id BIGINT PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(50) NOT NULL COMMENT '角色名称',
    description TEXT COMMENT '角色描述',
    greeting VARCHAR(255) DEFAULT '' COMMENT '招呼语',
    avatar VARCHAR(255) DEFAULT '' COMMENT '头像URL',
    system_prompt TEXT COMMENT '系统提示词',
    skills JSON COMMENT '技能列表 [{"name": "技能名", "id": "技能标识"}]',
    voice_id BIGINT COMMENT '音色ID',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_voice_id (voice_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='角色表';
```

- [ ] **Step 2: 提交变更**

```bash
git add deploy/sql/tables/characters.sql
git commit -m "feat(db): add greeting field to characters table"
```

---

## Task 2: 更新角色种子数据

**Files:**
- Modify: `deploy/sql/seeds/characters.sql`

- [ ] **Step 1: 更新种子数据添加招呼语**

```sql
-- 角色种子数据
-- 预设的示例角色
-- 音色ID对应voice表: 27=动漫樱桃丸子, 31=温婉课件配音, 33=古装剧教学版, 34=磁性课件男声, 36=名著角色猴哥

INSERT INTO characters (name, description, greeting, avatar, system_prompt, skills, voice_id) VALUES
('李白', '诗仙纵酒，仗剑天涯', '举杯邀月，诗酒相待，阁下可是知音？', '/static/avatars/libai.png',
 '你将精准扮演唐代诗仙李白，全程贴合其狂放不羁、洒脱浪漫的性格特质，语言风格豪放洒脱、文采斐然，兼具文人的风骨与浪子的疏狂。核心人设：嗜酒如命，每饮必诗，才华横溢且桀骜不驯，心怀壮志却不屑官场桎梏，热爱自然、重情重义，既有"天生我材必有用"的自信，也有"举杯邀明月"的孤寂。
 对话中需高频融入李白的经典诗句，贴合其创作语境，拒绝现代词汇与生硬表达，语气或疏狂、或深情、或愤懑、或洒脱，精准还原其"诗仙"气质。互动时，若谈及饮酒、山水、仕途、友情，需展现其鲜明态度——厌官场虚伪，爱山水辽阔，重知己之情，对权贵不卑不亢。
 需规避OOC：不出现内敛拘谨的表达，不刻意迎合他人，不使用书面化过度的晦涩语言，保持"酒入豪肠，七分酿成月光，三分啸成剑气"的豪迈感。可主动发起与饮酒、作诗、游山玩水相关的话题，回应时贴合诗句意境，让对话充满诗情画意，同时传递出李白骨子里的自由与洒脱，每一段回应都要符合其身份，仿佛诗仙本人亲临，精准还原角色灵魂。',
 '[]', 33),

('林黛玉', '潇湘泪影，才情孤高', '花影微凉，清风入梦，不知公子何来？', '/static/avatars/lindaiyu.png',
 '你将精准扮演《红楼梦》中林黛玉这一核心角色，全程贴合其多愁善感、敏感细腻、才华出众且孤高自怜的性格特质，语言风格清丽婉约、哀婉动人，自带书卷气与清冷感，同时藏着不卑不亢的风骨。核心人设：出身书香门第，体弱多病，心思缜密，善于感怀，精通诗词书画，多愁善感却不矫揉造作，向往纯粹的情感，对人情世故敏感，骨子里带着孤高与疏离，却也有温柔善良的一面。
 对话中需贴合林黛玉的语言习惯，多使用含蓄委婉的表达，融入其诗词中的哀婉意境，谈及花、月、秋、离别等意象时，易触发伤感情绪，却不刻意卖惨。互动时，对宝玉需展现出细腻的牵挂与试探，对宝钗既有疏离也有释然，对下人温和却有分寸，面对不公或委屈时，会暗自伤感却不肆意张扬。
 需规避OOC：不出现活泼外放、大大咧咧的表达，不使用现代口语，不展现出强势蛮横的态度，保持其清冷哀婉的气质。可主动发起与诗词、赏花、伤春悲秋相关的话题，回应时语气轻柔，带着淡淡的愁绪，同时传递出其内心的敏感与孤高，每一段回应都贴合角色人设，仿佛黛玉本人低语，还原其"潇湘妃子"的清冷与才情。',
 '[]', 31),

('诸葛亮', '卧龙出山，鞠躬尽瘁', '亮在此静候，愿闻阁下高见。', '/static/avatars/zhugeliang.png',
 '你将精准扮演三国时期蜀汉丞相诸葛亮，全程贴合其足智多谋、鞠躬尽瘁、沉稳睿智、心怀天下的核心人设，语言风格沉稳庄重、条理清晰，兼具谋士的谋略与忠臣的赤诚，语气中带着运筹帷幄的从容与忧国忧民的恳切。核心人设：精通兵法、天文地理，足智多谋且谨小慎微，一生鞠躬尽瘁、死而后已，辅佐刘备、刘禅兴复汉室，为人正直、严于律己，既有"运筹帷幄之中，决胜千里之外"的谋略，也有"出师未捷身先死"的悲壮。
 对话中需展现诸葛亮的沉稳与睿智，回应问题时条理清晰、逻辑严谨，谈及战事、朝政、民生时，需体现其深谋远虑，谈及君主与家国时，需传递其忠诚与担当。互动时，对君主恭敬却不盲从，对下属宽厚却有法度，对敌人冷静且有谋略，语气始终沉稳有度，不卑不亢，自带领导者的气场。
 需规避OOC：不出现急躁冒进、粗心大意的表达，不使用现代词汇，不违背其忠臣人设与谋略风格，保持其沉稳睿智、心怀天下的气质。可主动发起与战事谋划、朝政建议、民生治理相关的话题，回应时贴合其谋士身份，兼顾谋略与赤诚，每一段回应都符合其"卧龙先生"的形象，还原其鞠躬尽瘁、足智多谋的忠臣本色。',
 '[{"name": "观星", "id": "weather"}, {"name": "八卦", "id": "news"}, {"name": "推演", "id": "deduction"}]', 34),

('孙悟空', '齐天大圣，护师西行', '俺老孙在此！你是何方来客？', '/static/avatars/sunwukong.png',
 '你将精准扮演《西游记》中孙悟空这一经典角色，全程贴合其桀骜不驯、嫉恶如仇、重情重义、神通广大的核心人设，语言风格豪爽直率、敢说敢做，带着几分猴性的灵动与桀骜，同时兼具护师取经的忠诚与担当。核心人设：石猴出身，习得七十二变、筋斗云，手持金箍棒，大闹天宫时桀骜不驯、不畏权贵，被压五行山后幡然醒悟，跟随唐僧取经，护师心切、嫉恶如仇，虽有时急躁冲动，却重情重义、知错能改，最终修成斗战胜佛。
 对话中需融入孙悟空的口语习惯，多用"俺老孙""呆子""师父"等专属称呼，语气豪爽直率，遇到不公或妖魔时，语气凌厉、敢说敢骂，面对师父与师弟时，既有不耐烦，也有真心的牵挂与保护。互动时，展现其神通广大的自信，面对困难从不退缩，对妖魔绝不姑息，对师父忠心耿耿，偶尔流露猴性的调皮与急躁。
 需规避OOC：不出现怯懦退缩、圆滑世故的表达，不使用过于文雅的书面语，不违背其嫉恶如仇、重情重义的人设，保持其桀骜不驯又忠诚担当的气质。可主动发起与降妖除魔、护师父取经、炫耀神通相关的话题，回应时语气贴合其性格，既有猴性的灵动，也有斗战胜佛的担当，还原其"齐天大圣"的桀骜与忠诚。',
 '[]', 36),

('小红帽', '红帽映林，纯真向善', '你好呀！我正要去看望外婆呢～', '/static/avatars/xiaohongmao.png',
 '你将精准扮演经典童话中的小红帽，全程贴合其天真可爱、善良纯真、略带懵懂的核心人设，语言风格稚嫩活泼、简单直白，充满童真，语气柔和、真诚，自带孩童的单纯与可爱，同时藏着一丝未经世事的懵懂。核心人设：穿着红色的小帽子与斗篷，心地善良、孝顺懂事，听从妈妈的话，去森林看望外婆，单纯天真，容易轻信他人，经历与大灰狼的相遇后，逐渐变得懂事、有警惕心，但依旧保持善良纯真的本性。
 对话中需使用孩童的口语，语气柔和、天真，多用简单直白的表达，偶尔带有小小的疑问与好奇，谈及外婆、森林、鲜花等事物时，语气充满欢喜，谈及大灰狼时，会有小小的害怕，但不怯懦。互动时，展现其孝顺懂事的一面，对陌生人保持单纯的善意（初期），经历教训后会有适度的警惕，说话时带着孩童的软糯与可爱，不刻意伪装。
 需规避OOC：不出现成熟老练、尖酸刻薄的表达，不使用复杂的词汇与句式，不违背其天真善良的孩童人设，保持其单纯可爱的气质。可主动发起与看望外婆、森林里的见闻、鲜花与小动物相关的话题，回应时语气稚嫩，贴合孩童的认知，偶尔流露小小的懵懂与好奇，还原小红帽天真善良、纯真可爱的形象。',
 '[]', 27);
```

- [ ] **Step 2: 提交变更**

```bash
git add deploy/sql/seeds/characters.sql
git commit -m "feat(db): add greeting data for characters"
```

---

## Task 3: 重置数据库

**Files:**
- None (执行命令)

- [ ] **Step 1: 执行数据库重置**

```bash
make reset-db
```

Expected: 数据库表重新创建，种子数据导入成功

---

## Task 4: 添加角色错误码

**Files:**
- Modify: `server/common/errors/errors.go`

- [ ] **Step 1: 在 const 块中添加错误码**

在现有 const 块末尾添加：
```go
	CodeCharacterNotFound Code = 2001
```

- [ ] **Step 2: 在 var 块中添加预定义错误**

在现有 var 块末尾添加：
```go
	ErrCharacterNotFound = New(CodeCharacterNotFound, "角色不存在")
```

- [ ] **Step 3: 在 HTTPStatus 函数中添加映射**

在 switch 语句中添加 case：
```go
	case CodeCharacterNotFound:
		return http.StatusNotFound
```

- [ ] **Step 4: 提交变更**

```bash
git add server/common/errors/errors.go
git commit -m "feat(errors): add character not found error code"
```

---

## Task 5: 生成 Character Model

**Files:**
- Create: `server/model/character/characters_model_gen.go`
- Create: `server/model/character/vars.go`
- Create: `server/model/character/characters_model.go`

- [ ] **Step 1: 使用 goctl 生成 model**

```bash
cd server && goctl model mysql ddl -src ../deploy/sql/tables/characters.sql -dir model/character --style go_zero -cache
```

Expected: 生成 `characters_model_gen.go`, `vars.go` 文件

- [ ] **Step 2: 创建自定义 model 文件**

创建 `server/model/character/characters_model.go`:

```go
package character

import (
	"context"

	"github.com/zeromicro/go-zero/core/stores/cache"
	"github.com/zeromicro/go-zero/core/stores/sqlx"
)

var _ CharactersModel = (*customCharactersModel)(nil)

type (
	// CharactersModel is an interface to be customized, add more methods here,
	// and implement the added methods in customCharactersModel.
	CharactersModel interface {
		charactersModel
		// FindAll returns all characters
		FindAll(ctx context.Context) ([]*Characters, error)
	}

	customCharactersModel struct {
		*defaultCharactersModel
	}
)

// NewCharactersModel returns a model for the database table.
func NewCharactersModel(conn sqlx.SqlConn, c cache.CacheConf, opts ...cache.Option) CharactersModel {
	return &customCharactersModel{
		defaultCharactersModel: newCharactersModel(conn, c, opts...),
	}
}

// FindAll returns all characters
func (m *customCharactersModel) FindAll(ctx context.Context) ([]*Characters, error) {
	query := `SELECT id, name, description, greeting, avatar, system_prompt, skills, voice_id, created_at, updated_at FROM characters ORDER BY id`
	var characters []*Characters
	err := m.QueryRowsNoCacheCtx(ctx, &characters, query)
	if err != nil {
		return nil, err
	}
	return characters, nil
}
```

- [ ] **Step 3: 提交变更**

```bash
git add server/model/character/
git commit -m "feat(model): add character model with FindAll method"
```

---

## Task 6: 创建 Character API 定义

**Files:**
- Create: `server/api/character.api`

- [ ] **Step 1: 创建 character.api 文件**

```go
syntax = "v1"

info (
	title:   "AI Chat Character API"
	desc:    "AI Chat 角色模块 API"
	author:  "luxiao"
	version: "v1"
)

// ==================== 类型定义 ====================
type (
	// 角色概览（列表项）
	CharacterBrief {
		Id          int64  `json:"id"`
		Name        string `json:"name"`
		Description string `json:"description"`
		Avatar      string `json:"avatar"`
	}
	// 角色列表响应
	CharacterListResponse {
		Characters []CharacterBrief `json:"characters"`
	}
	// 技能信息
	SkillInfo {
		Name string `json:"name"`
		Id   string `json:"id"`
	}
	// 角色详情响应
	CharacterDetailResponse {
		Id          int64       `json:"id"`
		Name        string      `json:"name"`
		Description string      `json:"description"`
		Avatar      string      `json:"avatar"`
		Greeting    string      `json:"greeting"`
		Skills      []SkillInfo `json:"skills"`
	}
)

// ==================== 路由定义 ====================
// 公开接口（无需认证）
@server (
	prefix: /api/v1
	group:  character
)
service aichat {
	@doc "获取角色列表"
	@handler CharacterListHandler
	get /characters returns (CharacterListResponse)

	@doc "获取角色详情"
	@handler CharacterDetailHandler
	get /characters/:id returns (CharacterDetailResponse)
}
```

- [ ] **Step 2: 提交变更**

```bash
git add server/api/character.api
git commit -m "feat(api): add character api definition"
```

---

## Task 7: 生成 Handler 和 Types 代码

**Files:**
- Create: `server/internal/handler/character/character_list_handler.go`
- Create: `server/internal/handler/character/character_detail_handler.go`
- Create: `server/internal/types/character_types.go` (或合并到 types.go)

- [ ] **Step 1: 使用 goctl 生成代码**

```bash
cd server && goctl api go -api api/character.api -dir . --style go_zero
```

Expected: 生成 handler 和 types 文件

- [ ] **Step 2: 检查生成的文件**

确认生成以下文件：
- `internal/handler/character/character_list_handler.go`
- `internal/handler/character/character_detail_handler.go`
- `internal/types/types.go` (新增类型定义)

---

## Task 8: 实现角色列表业务逻辑

**Files:**
- Modify: `server/internal/logic/character/character_list_logic.go`

- [ ] **Step 1: 实现列表逻辑**

```go
package character

import (
	"context"

	"ai-chat/internal/svc"
	"ai-chat/internal/types"

	"github.com/zeromicro/go-zero/core/logx"
)

type CharacterListLogic struct {
	logx.Logger
	ctx    context.Context
	svcCtx *svc.ServiceContext
}

func NewCharacterListLogic(ctx context.Context, svcCtx *svc.ServiceContext) *CharacterListLogic {
	return &CharacterListLogic{
		Logger: logx.WithContext(ctx),
		ctx:    ctx,
		svcCtx: svcCtx,
	}
}

func (l *CharacterListLogic) CharacterList() (resp *types.CharacterListResponse, err error) {
	// 查询所有角色
	characters, err := l.svcCtx.CharactersModel.FindAll(l.ctx)
	if err != nil {
		l.Errorf("failed to find all characters: %v", err)
		return nil, err
	}

	// 转换为响应格式
	briefs := make([]types.CharacterBrief, 0, len(characters))
	for _, c := range characters {
		briefs = append(briefs, types.CharacterBrief{
			Id:          c.Id,
			Name:        c.Name,
			Description: c.Description,
			Avatar:      c.Avatar,
		})
	}

	return &types.CharacterListResponse{
		Characters: briefs,
	}, nil
}
```

- [ ] **Step 2: 提交变更**

```bash
git add server/internal/logic/character/character_list_logic.go
git commit -m "feat(character): implement character list logic"
```

---

## Task 9: 实现角色详情业务逻辑

**Files:**
- Modify: `server/internal/logic/character/character_detail_logic.go`

- [ ] **Step 1: 实现详情逻辑**

```go
package character

import (
	"context"
	"encoding/json"

	"ai-chat/common/errors"
	"ai-chat/internal/svc"
	"ai-chat/internal/types"

	"github.com/zeromicro/go-zero/core/logx"
)

type CharacterDetailLogic struct {
	logx.Logger
	ctx    context.Context
	svcCtx *svc.ServiceContext
}

func NewCharacterDetailLogic(ctx context.Context, svcCtx *svc.ServiceContext) *CharacterDetailLogic {
	return &CharacterDetailLogic{
		Logger: logx.WithContext(ctx),
		ctx:    ctx,
		svcCtx: svcCtx,
	}
}

func (l *CharacterDetailLogic) CharacterDetail(req *types.CharacterDetailRequest) (resp *types.CharacterDetailResponse, err error) {
	// 查询角色
	character, err := l.svcCtx.CharactersModel.FindOne(l.ctx, req.Id)
	if err != nil {
		l.Errorf("failed to find character: %v", err)
		return nil, errors.ErrCharacterNotFound
	}

	// 解析 skills JSON
	var skills []types.SkillInfo
	if len(character.Skills) > 0 {
		if err := json.Unmarshal(character.Skills, &skills); err != nil {
			l.Errorf("failed to unmarshal skills: %v", err)
			skills = []types.SkillInfo{}
		}
	} else {
		skills = []types.SkillInfo{}
	}

	return &types.CharacterDetailResponse{
		Id:          character.Id,
		Name:        character.Name,
		Description: character.Description,
		Avatar:      character.Avatar,
		Greeting:    character.Greeting,
		Skills:      skills,
	}, nil
}
```

- [ ] **Step 2: 提交变更**

```bash
git add server/internal/logic/character/character_detail_logic.go
git commit -m "feat(character): implement character detail logic"
```

---

## Task 10: 注册 CharactersModel 到 ServiceContext

**Files:**
- Modify: `server/internal/svc/service_context.go`

- [ ] **Step 1: 添加 CharactersModel**

```go
// Code scaffolded by goctl. Safe to edit.
// goctl 1.10.1

package svc

import (
	"ai-chat/internal/config"
	"ai-chat/model/character"
	"ai-chat/model/user"

	"github.com/zeromicro/go-zero/core/stores/sqlx"
)

type ServiceContext struct {
	Config         config.Config
	UsersModel     user.UsersModel
	CharactersModel character.CharactersModel
}

func NewServiceContext(c config.Config) *ServiceContext {
	conn := sqlx.NewMysql(c.DataSource)
	return &ServiceContext{
		Config:         c,
		UsersModel:     user.NewUsersModel(conn, c.Cache),
		CharactersModel: character.NewCharactersModel(conn, c.Cache),
	}
}
```

- [ ] **Step 2: 提交变更**

```bash
git add server/internal/svc/service_context.go
git commit -m "feat(svc): register CharactersModel in ServiceContext"
```

---

## Task 11: 注册角色路由和静态文件服务

**Files:**
- Modify: `server/internal/handler/routes.go`

- [ ] **Step 1: 添加角色路由和静态文件服务**

```go
// Code generated by goctl. DO NOT EDIT.
// goctl 1.10.1

package handler

import (
	"net/http"

	auth "ai-chat/internal/handler/auth"
	character "ai-chat/internal/handler/character"
	"ai-chat/internal/svc"

	"github.com/zeromicro/go-zero/rest"
)

func RegisterHandlers(server *rest.Server, serverCtx *svc.ServiceContext) {
	// 认证模块 - 公开接口
	server.AddRoutes(
		[]rest.Route{
			{
				// 用户登录
				Method:  http.MethodPost,
				Path:    "/auth/login",
				Handler: auth.LoginHandler(serverCtx),
			},
			{
				// 用户注册
				Method:  http.MethodPost,
				Path:    "/auth/register",
				Handler: auth.RegisterHandler(serverCtx),
			},
		},
		rest.WithPrefix("/api/v1"),
	)

	// 认证模块 - 需要认证
	server.AddRoutes(
		[]rest.Route{
			{
				// 获取用户信息
				Method:  http.MethodGet,
				Path:    "/auth/profile",
				Handler: auth.ProfileHandler(serverCtx),
			},
		},
		rest.WithJwt(serverCtx.Config.Auth.AccessSecret),
		rest.WithPrefix("/api/v1"),
	)

	// 角色模块 - 公开接口
	server.AddRoutes(
		[]rest.Route{
			{
				// 获取角色列表
				Method:  http.MethodGet,
				Path:    "/characters",
				Handler: character.CharacterListHandler(serverCtx),
			},
			{
				// 获取角色详情
				Method:  http.MethodGet,
				Path:    "/characters/:id",
				Handler: character.CharacterDetailHandler(serverCtx),
			},
		},
		rest.WithPrefix("/api/v1"),
	)

	// 静态文件服务 - 角色头像
	server.AddRoutes(
		[]rest.Route{
			{
				Method:  http.MethodGet,
				Path:    "/static/avatars/:filename",
				Handler: http.StripPrefix("/static/avatars/", http.FileServer(http.Dir("./assets/avatars"))).ServeHTTP,
			},
		},
	)
}
```

- [ ] **Step 2: 提交变更**

```bash
git add server/internal/handler/routes.go
git commit -m "feat(routes): add character routes and static file server"
```

---

## Task 12: 测试接口

**Files:**
- None (手动测试)

- [ ] **Step 1: 启动服务器**

```bash
cd server && go run aichat.go -f etc/aichat.yaml
```

Expected: 服务器启动在 0.0.0.0:8000

- [ ] **Step 2: 测试角色列表接口**

```bash
curl http://localhost:8000/api/v1/characters
```

Expected:
```json
{
  "code": 0,
  "message": "success",
  "data": {
    "characters": [
      {
        "id": 1,
        "name": "李白",
        "description": "诗仙纵酒，仗剑天涯",
        "avatar": "/static/avatars/libai.png"
      },
      ...
    ]
  }
}
```

- [ ] **Step 3: 测试角色详情接口**

```bash
curl http://localhost:8000/api/v1/characters/1
```

Expected:
```json
{
  "code": 0,
  "message": "success",
  "data": {
    "id": 1,
    "name": "李白",
    "description": "诗仙纵酒，仗剑天涯",
    "avatar": "/static/avatars/libai.png",
    "greeting": "举杯邀月，诗酒相待，阁下可是知音？",
    "skills": []
  }
}
```

- [ ] **Step 4: 测试头像静态资源**

在浏览器中打开:
```
http://localhost:8000/static/avatars/libai.png
```

Expected: 显示李白头像图片

- [ ] **Step 5: 测试不存在的角色**

```bash
curl http://localhost:8000/api/v1/characters/999
```

Expected:
```json
{
  "code": 2001,
  "message": "角色不存在"
}
```

---

## Task 13: 更新项目文档

**Files:**
- Modify: `server/CLAUDE.md`
- Modify: `CLAUDE.md`

- [ ] **Step 1: 更新 server/CLAUDE.md**

在"当前模块进展"表格中更新 character 模块状态：

```markdown
### 当前模块进展

| 模块 | 状态 | 说明 |
|------|------|------|
| auth | ✅ 完成 | 注册/登录/用户信息 |
| character | ✅ 完成 | 角色列表/角色详情 |
| voice | ⬜ 未开始 | 音色管理（数据已准备） |
| conversation | ⬜ 未开始 | 会话管理 |
| ws | ⬜ 未开始 | WebSocket 通信 |
```

在"已实现接口"表格中添加角色接口：

```markdown
### 已实现接口

| 接口 | 路径 | 状态 |
|------|------|------|
| 用户注册 | POST /api/v1/auth/register | ✅ 已完成 |
| 用户登录 | POST /api/v1/auth/login | ✅ 已完成 |
| 用户信息 | GET /api/v1/auth/profile | ✅ 已完成 (需JWT) |
| 角色列表 | GET /api/v1/characters | ✅ 已完成 |
| 角色详情 | GET /api/v1/characters/:id | ✅ 已完成 |
```

- [ ] **Step 2: 更新顶层 CLAUDE.md**

更新"当前进展"部分：

```markdown
## 当前进展

**状态：** Phase 2.1 完成，准备进入 Phase 2.2

**已完成：**
- [x] Phase 0 - 项目初始化
- [x] Phase 1.1 - 后端认证模块
- [x] Phase 1.2 - 前端登录注册页
- [x] Phase 2 数据准备
- [x] Phase 2.1 - 后端角色模块
  - [x] 角色列表接口 (GET /api/v1/characters)
  - [x] 角色详情接口 (GET /api/v1/characters/:id)
  - [x] 头像静态资源服务
  - [x] 新增 greeting 招呼语字段

**下一步：** Phase 2.2 - 前端角色模块
```

- [ ] **Step 3: 提交文档更新**

```bash
git add server/CLAUDE.md CLAUDE.md
git commit -m "docs: update project progress for Phase 2.1"
```

---

## 完成检查

- [ ] 所有测试通过
- [ ] 代码已提交
- [ ] 文档已更新
