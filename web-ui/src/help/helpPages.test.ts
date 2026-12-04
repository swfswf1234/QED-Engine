/**
 * 使用手册四册的形态守护（REQ-031 二批改判 2026-10-16 用户裁决）
 * 守护三件事：四册节次同构、册名与界面字面一致、正文不写服务与运维口径。
 */
import { describe, expect, it } from 'vitest';
import { HELP_BLOCK_TITLES, HELP_PAGES, type HelpPageKey } from './sections';

const PAGE_KEYS: HelpPageKey[] = ['center', 'knowledge', 'course', 'practice'];

describe('使用手册四册形态守护', () => {
  it('四册节次恒为功能概览／使用说明／状态与限制（总册无愿景节，子册不多节）', () => {
    for (const key of PAGE_KEYS) {
      expect(HELP_PAGES[key].blocks.map((block) => block.kind)).toEqual(['overview', 'usage', 'notes']);
    }
  });

  it('节名唯一取自 kind 映射，且映射里没有愿景／后续规划', () => {
    expect(Object.values(HELP_BLOCK_TITLES)).toEqual(['功能概览', '使用说明', '状态与限制']);
  });

  it('手册正文不写服务与运维口径（只讲用户看得见、点得动的东西）', () => {
    const banned = ['8900', '服务', '离线', '降级', '不可达', '端口'];
    const text = PAGE_KEYS
      .map((key) => `${HELP_PAGES[key].title}\n${JSON.stringify(HELP_PAGES[key].blocks)}`)
      .join('\n');
    for (const token of banned) {
      expect(text, `手册正文出现运维口径「${token}」`).not.toContain(token);
    }
  });

  it('每册使用说明都是可执行步骤，概览与限制都是段落', () => {
    for (const key of PAGE_KEYS) {
      const [overview, usage, notes] = HELP_PAGES[key].blocks;
      expect(overview.paragraphs?.length).toBeGreaterThan(0);
      expect(usage.steps?.length).toBeGreaterThan(0);
      expect(usage.paragraphs).toBeUndefined();
      expect(notes.paragraphs?.length).toBeGreaterThan(0);
    }
  });

  it('四册册名与界面字面一致（面名统一为「知识探索」，2026-10-16 裁决）', () => {
    expect(HELP_PAGES.center.title).toBe('学习中心');
    expect(HELP_PAGES.knowledge.title).toBe('知识探索');
    expect(HELP_PAGES.course.title).toBe('课程学习');
    expect(HELP_PAGES.practice.title).toBe('课后练习');
    const crumbs = HELP_PAGES.knowledge.blocks[1].steps ?? [];
    expect(crumbs.some((step) => step.includes('面包屑「知识探索」'))).toBe(true);
  });

  it('课程学习册说的是书架清单 v2 口径，不残留旧新建流程与过程性术语（REQ-117 W8 / S4）', () => {
    const text = JSON.stringify(HELP_PAGES.course.blocks);
    for (const token of ['新建学习课程', '注册', '链路', '编译', '解析', '同步', '单元', '删除']) {
      expect(text, `课程学习册出现「${token}」`).not.toContain(token);
    }
    const steps = HELP_PAGES.course.blocks[1].steps ?? [];
    expect(steps.some((step) => step.includes('「刷新」'))).toBe(true);
    expect(steps.some((step) => step.includes('忽略'))).toBe(true);
    expect(steps.some((step) => step.includes('领域'))).toBe(true);
  });

  it('课程学习册与总册都是批注四段 v1.0 口径：两级目录、末尾三枚、右栏只读批注＋记录（REQ-117 W11＋REQ-144 W5）', () => {
    const text = JSON.stringify([HELP_PAGES.course.blocks, HELP_PAGES.center.blocks]);
    for (const token of [
      '学习工作台', '推进与批注', '修改目录', '本节学完', '继续加载', '本章候选', '确认入库',
      '本条学完', '跳过本条', '撤销勾选', '回到断点', '保留为候选', '这一条的总结与注解',
      // v1.0（ADR 0026 D10）：候选池与保留位随表退出，块级分组口径一并下线
      '点赞', '待整理', '已保留', '本条通用', '这一块', '生成本条总结', '出处页码',
      // REQ-144 W5：右栏收敛为批注四段闭集，学习交流三段口径＋两枚生成钮＋提问位随段下线
      '学习交流', '学习要点', '详解', '备注', '生成本条注解', '生成本章', '长文正文', '暂未开放', '提问',
      // REQ-144 W4：中栏四句说明话术下线，手册不许再引用界面不存在的那一句
      '这一条读完了', '正文按整章呈现', '这一条还没有定位到书页', '正文就排在这里',
    ]) {
      expect(text, `课程学习册或总册出现旧口径「${token}」`).not.toContain(token);
    }
    const overview = HELP_PAGES.course.blocks[0].paragraphs ?? [];
    expect(overview.some((p) => p.includes('章下就是您要逐条读完的知识点'))).toBe(true);
    const steps = HELP_PAGES.course.blocks[1].steps ?? [];
    for (const phrase of ['批注', '本章总结', '本章学习导读', '知识点总结', '记录', '保存记录', '已掌握并下一条', '下一条']) {
      expect(steps.some((step) => step.includes(phrase)), `课程学习册使用说明缺「${phrase}」`).toBe(true);
    }
    const notes = HELP_PAGES.course.blocks[2].paragraphs ?? [];
    expect(notes.some((p) => p.includes('整章阅读记不进进度'))).toBe(true);
    expect(HELP_PAGES.center.blocks[1].steps?.some((step) => step.includes('已掌握并下一条'))).toBe(true);
  });

  // 知识探索册按图谱版式重写：教「横向深度 × 方向泳道 × 悬停卡」的读法，
  // 不写后台话术（已确认／候选／陆续），不残留旧星图话术（星图／光晕／竖虚线／滚轮缩放）
  it('知识探索册按课程图谱口径，正文不出现后台话术与旧星图读法', () => {
    const blocks = HELP_PAGES.knowledge.blocks;
    const text = JSON.stringify(blocks);
    for (const token of ['已确认', '候选', '待选', '复习', '解析', '同步', '入库', '陆续',
                         '星图', '光晕', '星空', '竖虚线', '光点', '滚轮缩放']) {
      expect(text, `知识探索册出现不实或旧版式话术「${token}」`).not.toContain(token);
    }
    const overview = blocks[0].paragraphs ?? [];
    expect(overview.some((p) => p.includes('从左到右'))).toBe(true);
    expect(overview.some((p) => p.includes('学习方向'))).toBe(true);
    const steps = blocks[1].steps ?? [];
    expect(steps.some((s) => s.includes('实线'))).toBe(true);
    expect(steps.some((s) => s.includes('虚线'))).toBe(true);
    expect(steps.some((s) => s.includes('章名'))).toBe(true);
  });

  // REQ-130 §A／R8：核心屏改单题流，旧四区（今日面板／题源工作区／已梳习题／错题本）的话术不许留在册上
  // §4/§5/§6 三裁（用户 2026-11-18）：解答＝题卡下方同屏框（不弹窗）、来源行不写、没题解的题不出列，
  // 所以「弹出／关闭」「来源：」「该题暂无解答」这三类旧话术回到册上即判红。
  it('课后练习册是单题流口径，不残留旧四区与旧解答话术', () => {
    const blocks = HELP_PAGES.practice.blocks;
    const text = JSON.stringify(blocks);
    for (const token of [
      '一屏三区', '今日面板', '题源工作区', '已梳习题', '错题本', '题源书', '抽取', '确认入库',
      '提交作答', '复习队列', '选择课程', '判分', '翻开背文',
      '该题暂无解答', '来源：', 'p.页码', '弹出',
    ]) {
      expect(text, `课后练习册出现旧口径「${token}」`).not.toContain(token);
    }
    const steps = blocks[1].steps ?? [];
    for (const phrase of ['领域', '课程归属', '知识点', '上一题', '下一题', '查看解答', '收起解答', '刷新']) {
      expect(steps.some((step) => step.includes(phrase)), `课后练习册使用说明缺「${phrase}」`).toBe(true);
    }
    const overview = blocks[0].paragraphs ?? [];
    expect(overview.some((p) => p.includes('基础课'))).toBe(true);
    expect(overview.some((p) => p.includes('题面和解答都齐备'))).toBe(true);
    const notes = blocks[2].paragraphs ?? [];
    // 2026-11-22 用户令：状态模型简化为「正常＋系统异常」，手册不再描述三类业务空态
    expect(notes.some((p) => p.includes('领域下拉里只列有题的领域'))).toBe(true);
    expect(notes.some((p) => p.includes('练习数据读取失败'))).toBe(true);
    for (const gone of ['这个领域还没有可练的题', '这些课程还没学到', '这些题还没配齐解答',
                        '课程目录暂时不可用', '暂时取不到解答']) {
      expect(notes.some((p) => p.includes(gone)), `课后练习册仍在描述旧空态「${gone}」`).toBe(false);
    }
  });

  it('总册三条入口的说明句就是首页三卡的一句话（同源不漂移）', () => {
    const entries = HELP_PAGES.center.entries ?? [];
    expect(entries.map((entry) => entry.name)).toEqual(['知识探索', '课程学习', '课后练习']);
    expect(entries.map((entry) => entry.page)).toEqual(['knowledge', 'course', 'practice']);
    expect(entries[0].desc).toContain('课程图谱');
    expect(entries[1].desc).toContain('章节与知识点');
    expect(entries[2].desc).toContain('研读进度');
  });
});
