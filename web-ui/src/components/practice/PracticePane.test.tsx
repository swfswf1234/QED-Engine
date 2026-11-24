/**
 * 练习面「题源工作区 + 本课题卡」单测（题源选择 → 抽取预览 → 确认入库 → 题卡作答，全程只走 mock fetch）。
 * 归属口径＝课级全量（REQ-106 裁决 R2）：不传 kp、无章/节选择器，题行 kp_id 只作归属标签展示。
 */
import { beforeEach, describe, expect, it } from 'vitest';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import PracticePane from './PracticePane';
import { mockFetch } from '../../test/setup';
import { usePracticeStore } from '../../stores/practice';
import type { QuestionRow } from '../../api/learn';

function jsonResponse(body: unknown, status = 200) {
  return Promise.resolve(
    new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } }),
  );
}

const BOOKS = {
  course_id: 'ma',
  books: [
    { book_id: 'b07', title: '习题选', roles: ['exercises'], course_id: 'ma', parse_status: 'pending', page_count: 400, parsed_pages: 400 },
    { book_id: 'b05', title: '教材', roles: ['textbook'], course_id: 'ma', parse_status: 'pending', page_count: 317, parsed_pages: 317 },
  ],
};

const PAGE = {
  page_no: 12,
  image_url: '',
  markdown: '',
  blocks: {
    page: 12,
    blocks: [
      { type: 'paragraph', bbox: [0, 0, 10, 10], text: '1、求极限 lim(x→0) sin x / x（A．1 B．0 C．不存在 D．∞）。' },
      { type: 'paragraph', bbox: [0, 0, 10, 10], text: '1、解：B。' },
    ],
  },
};

const ROW: QuestionRow = {
  question_id: 'q-1', course_id: 'ma', kind: 'quiz', question_type: 'choice',
  stem: '求极限 lim(x→0) sin x / x', options: null, answer_back: '', difficulty: 'medium',
  kp_type: 'concept', kp_id: 'kp-c1', source_kind: 'exercise_book', book_ref: 'b07',
  source_ref: null, answer_source: 'same_page', gen_batch: 'workbench-extract', model_ref: '',
  meta: {}, retired: false, created_at: '', updated_at: '',
};

/** 梳理屏同步进来的闪卡（`source_ref.node_id` 是「已梳」判据；题面已带章名＋题号） */
const CURATED: QuestionRow = {
  question_id: 'q-ex1', course_id: 'ma', kp_id: null, kind: 'flashcard', question_type: null,
  stem: '第1章 实数 1.\n\n证明 $\\sqrt{2}$ 不是有理数。', options: null,
  answer_back: '反设 $\\sqrt{2}=p/q$，奇偶性矛盾。', difficulty: 'medium', kp_type: null,
  source_kind: 'textbook_chapter', book_ref: 'b05', answer_source: 'same_page',
  source_ref: { node_id: 'afx-q1', label: '1', chapter_name: '第1章 实数', page_start: 30, page_end: 30 },
  gen_batch: '', model_ref: '', meta: {}, retired: false, created_at: '', updated_at: '',
};
const CURATED_B: QuestionRow = {
  ...CURATED,
  question_id: 'q-ex2',
  book_ref: 'b07',
  stem: '第2章 数列极限 5.\n\n求 $\\lim_{n\\to\\infty} 1/n$。',
  source_ref: { node_id: 'afx-q2', label: '5', chapter_name: '第2章 数列极限', page_start: 51, page_end: 51 },
};

const calls: string[] = [];
let posted: Record<string, unknown> | null = null;
let attemptPost: Record<string, unknown> | null = null;
let questionRows: QuestionRow[] = [ROW];

beforeEach(() => {
  calls.length = 0;
  posted = null;
  attemptPost = null;
  questionRows = [ROW];
  usePracticeStore.setState({
    courseId: null, sourceBooks: [], sourceBookId: null, answerBookId: null,
    range: null, answerRange: null, extracting: false, drafts: [], unrecognized: [],
    extractNotices: [], questions: [], dueTasks: [], mistakes: [], mistakeStats: null,
    totalDue: 0, lastResult: null, loading: false, error: null, notice: null,
  });
  mockFetch.mockImplementation((url: string, init?: { method?: string; body?: string }) => {
    calls.push(`${init?.method ?? 'GET'} ${url}`);
    if (url.includes('/learn/question-books')) return jsonResponse(BOOKS);
    if (url.includes('/pages/')) return jsonResponse(PAGE);
    if (url.includes('/learn/attempts') && init?.method === 'POST') {
      attemptPost = JSON.parse(String(init.body));
      return jsonResponse({
        attempt_id: 1, question_id: 'q-ex1', is_correct: true, method: 'self', judge_note: '',
        score_trend: 'new', resolved: false, answered_at: '', expected_answer: null, explanation: null,
        review: {
          target_kind: 'question', target_id: 'q-ex1', kp_type: null,
          interval_index: 1, due_at: '', next_due_at: '',
        },
      });
    }
    if (url.includes('/learn/questions') && init?.method === 'POST') {
      posted = JSON.parse(String(init.body));
      return jsonResponse({
        created: 1, skipped_duplicates: 0, gen_batch: 'workbench-extract', model_ref: '', questions: [ROW],
      });
    }
    if (url.includes('/learn/questions')) return jsonResponse({ questions: questionRows, total: questionRows.length });
    if (url.includes('/learn/review/due')) return jsonResponse({ course_id: 'ma', tasks: [], total_due: 0 });
    if (url.includes('/learn/mistakes')) {
      return jsonResponse({ items: [], total: 0, stats: { total: 0, wrong: 0, unresolved: 0, bookmarked: 0, due_today: 0 } });
    }
    return Promise.reject(new TypeError(`no route: ${url}`));
  });
});

describe('练习面题源工作区 PracticePane（课级全量）', () => {
  it('进面拉题源书目并加载本课题，未填页范围时抽取按钮禁用', async () => {
    render(<PracticePane courseId="ma" />);
    expect(await screen.findByText('本课题（1）')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /抽取题目/ })).toBeDisabled();
    expect(screen.getByText(/v1 抽取式/)).toBeInTheDocument();
    expect(calls.filter((c) => c.includes('/learn/questions?'))[0]).not.toMatch(/kp=/);
  });

  it('选题源书 + 页范围后抽取：出现确认面板与草稿，本课题列表随后端重取刷新', async () => {
    render(<PracticePane courseId="ma" />);
    fireEvent.mouseDown(screen.getByRole('combobox', { name: '题源书' }));
    fireEvent.click(await screen.findByText('习题选（exercises）'));
    fireEvent.change(screen.getByLabelText('抽取起页'), { target: { value: '12' } });
    fireEvent.change(screen.getByLabelText('抽取止页'), { target: { value: '12' } });
    fireEvent.click(screen.getByRole('button', { name: /抽取题目/ }));
    expect(await screen.findByText('抽取预览（人工确认后入库）')).toBeInTheDocument();
    expect(screen.getByLabelText('题 1 题面')).toBeInTheDocument();
  });

  it('确认入库提交 course_id 与课级归属（kp_id 留空），并按题源 roles 定型', async () => {
    render(<PracticePane courseId="ma" />);
    fireEvent.mouseDown(screen.getByRole('combobox', { name: '题源书' }));
    fireEvent.click(await screen.findByText('习题选（exercises）'));
    fireEvent.change(screen.getByLabelText('抽取起页'), { target: { value: '12' } });
    fireEvent.change(screen.getByLabelText('抽取止页'), { target: { value: '12' } });
    fireEvent.click(screen.getByRole('button', { name: /抽取题目/ }));
    fireEvent.click(await screen.findByRole('button', { name: /确认入库/ }));
    await waitFor(() => expect(posted).not.toBeNull());
    expect(posted).toMatchObject({ course_id: 'ma', gen_batch: 'workbench-extract' });
    const items = (posted?.questions ?? []) as Array<Record<string, unknown>>;
    expect(items[0]).toMatchObject({ kp_id: null, source_kind: 'exercise_book', book_ref: 'b07' });
    expect(await screen.findByText('入库 1 题（跳重 0）')).toBeInTheDocument();
  });

  it('本课无题时给明确空态与下一步指引', async () => {
    questionRows = [];
    render(<PracticePane courseId="ma" />);
    expect(await screen.findByText(/还没有题，先从题源书抽取并确认入库/)).toBeInTheDocument();
    expect(screen.getByText('本课题（0）')).toBeInTheDocument();
  });

  it('题行 kp_id 只作归属标签展示，课级题（kp_id 为空）不出标签', async () => {
    questionRows = [ROW, { ...ROW, question_id: 'q-2', kp_id: null }];
    render(<PracticePane courseId="ma" />);
    expect(await screen.findByText('本课题（2）')).toBeInTheDocument();
    expect(screen.getByText('归属 kp-c1')).toBeInTheDocument();
    // kp_id 为空的课级题不补占位标签
    expect(screen.getAllByText(/归属/)).toHaveLength(1);
  });

  it('已梳习题按书／章分组且与本课题分离；两枚筛选只改本区', async () => {
    questionRows = [ROW, CURATED, CURATED_B];
    render(<PracticePane courseId="ma" />);
    expect(await screen.findByText('本课题（1）')).toBeInTheDocument();
    expect(screen.getByText('已梳习题（2/2）')).toBeInTheDocument();
    expect(screen.getByTestId('curated-group-第1章 实数')).toBeInTheDocument();
    expect(screen.getByTestId('curated-group-第2章 数列极限')).toBeInTheDocument();

    fireEvent.mouseDown(screen.getByRole('combobox', { name: '已梳书' }));
    fireEvent.click(await screen.findByText('教材·b05'));
    await waitFor(() => expect(screen.getByText('已梳习题（1/2）')).toBeInTheDocument());
    expect(screen.queryByTestId('curated-group-第2章 数列极限')).not.toBeInTheDocument();
    expect(screen.getByText('本课题（1）')).toBeInTheDocument();

    fireEvent.mouseDown(screen.getByRole('combobox', { name: '已梳章' }));
    fireEvent.click(await screen.findByRole('option', { name: '第1章 实数' }));
    await waitFor(() => expect(screen.getByText('已梳习题（1/2）')).toBeInTheDocument());
  });

  it('已梳闪卡就地自评：翻开看题解、记得走自评腿并回显判定', async () => {
    questionRows = [CURATED];
    render(<PracticePane courseId="ma" />);
    expect(await screen.findByText('已梳习题（1/1）')).toBeInTheDocument();
    fireEvent.click(await screen.findByText('翻开背文'));
    await waitFor(() => expect(screen.getByTestId('curated-question-q-ex1').textContent).toContain('奇偶性矛盾'));
    // antd 会在两个汉字之间自动补空格（「记 得」）
    fireEvent.click(screen.getByRole('button', { name: /记\s*得/ }));
    await waitFor(() => expect(attemptPost).toMatchObject({
      question_id: 'q-ex1', self_result: 'correct', origin: 'new',
    }));
    expect(await screen.findByText('已记住')).toBeInTheDocument();
  });

  it('无已梳习题＝本区出空态指引，本课题照常', async () => {
    render(<PracticePane courseId="ma" />);
    expect(await screen.findByText(/还没有已梳习题/)).toBeInTheDocument();
    expect(screen.getByText('本课题（1）')).toBeInTheDocument();
  });
});
