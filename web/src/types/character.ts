// 角色概览（列表项）
export interface CharacterBrief {
  id: number
  name: string
  description: string
  avatar: string
}

// 技能信息
export interface SkillInfo {
  name: string
  id: string
  desc?: string
}

// 角色详情
export interface CharacterDetail {
  id: number
  name: string
  description: string
  avatar: string
  greeting: string
  skills: SkillInfo[]
}
