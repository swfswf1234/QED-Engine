/**
 * 已梳习题分区（REQ-168 W4）：知识点梳理屏同步进库的习题（`source_ref.node_id` 是唯一判据，
 * 手动页区间抽取的题没有这一键）。按书／章筛选、按题包章名分组，闪卡就地自评并翻开看题解；
 * 作答仍走练习域既有 `POST /learn/attempts`（判分／自评同一条链，零新端点）。
 */
import { useMemo, useState } from 'react';
import { Card, Empty, Select, Space, Tag, Typography } from 'antd';
import QuestionCard from './QuestionCard';
import type { QuestionRow } from '../../api/learn';
import { usePracticeStore } from '../../stores/practice';

const { Text } = Typography;
const NO_CHAPTER = '__none__';

export function isCuratedQuestion(question: QuestionRow): boolean {
  const ref = question.source_ref;
  return Boolean(ref && typeof ref.node_id === 'string' && ref.node_id !== '');
}

/** 题包章名（同步时写进 `source_ref.chapter_name`；缺键＝未标章） */
export function curatedChapterOf(question: QuestionRow): string {
  const name = question.source_ref?.chapter_name;
  return typeof name === 'string' && name.trim() !== '' ? name : '';
}

const pageOf = (question: QuestionRow): number => {
  const page = question.source_ref?.page_start;
  return typeof page === 'number' ? page : Number.MAX_SAFE_INTEGER;
};

const labelOf = (question: QuestionRow): string => {
  const label = question.source_ref?.label;
  return typeof label === 'string' ? label : '';
};

export default function CuratedPractice() {
  const questions = usePracticeStore((s) => s.questions);
  const sourceBooks = usePracticeStore((s) => s.sourceBooks);
  const submitAttempt = usePracticeStore((s) => s.submitAttempt);
  const [bookFilter, setBookFilter] = useState('');
  const [chapterFilter, setChapterFilter] = useState('');

  const curated = useMemo(() => questions.filter(isCuratedQuestion), [questions]);
  const bookLabels = useMemo(
    () => new Map(sourceBooks.map((book) => [book.book_id, book.title])),
    [sourceBooks],
  );
  const bookOptions = useMemo(() => {
    const ids = [...new Set(curated.map((question) => question.book_ref).filter(Boolean))].sort();
    return ids.map((id) => ({ value: id, label: `${bookLabels.get(id) || id}·${id}` }));
  }, [curated, bookLabels]);
  const byBook = useMemo(
    () => (bookFilter ? curated.filter((question) => question.book_ref === bookFilter) : curated),
    [curated, bookFilter],
  );
  const chapterOptions = useMemo(() => {
    const keys = [...new Set(byBook.map((question) => curatedChapterOf(question) || NO_CHAPTER))]
      .sort((a, b) => (a === NO_CHAPTER ? 1 : b === NO_CHAPTER ? -1 : a.localeCompare(b, 'zh-Hans-CN')));
    return keys.map((key) => ({ value: key, label: key === NO_CHAPTER ? '未标章' : key }));
  }, [byBook]);
  const shown = useMemo(
    () => (chapterFilter
      ? byBook.filter((question) => (curatedChapterOf(question) || NO_CHAPTER) === chapterFilter)
      : byBook),
    [byBook, chapterFilter],
  );
  const groups = useMemo(() => {
    const map = new Map<string, QuestionRow[]>();
    for (const question of shown) {
      const key = curatedChapterOf(question) || NO_CHAPTER;
      map.set(key, [...(map.get(key) ?? []), question]);
    }
    return [...map.entries()]
      .map(([key, rows]) => [key, rows.slice().sort((a, b) => pageOf(a) - pageOf(b)
        || labelOf(a).localeCompare(labelOf(b), 'zh-Hans-CN', { numeric: true }))] as const)
      .sort(([a], [b]) => (a === NO_CHAPTER ? 1 : b === NO_CHAPTER ? -1 : a.localeCompare(b, 'zh-Hans-CN')));
  }, [shown]);

  return (
    <Card size="small" title={`已梳习题（${shown.length}/${curated.length}）`} data-testid="curated-practice">
      {curated.length === 0 ? (
        <Empty
          image={Empty.PRESENTED_IMAGE_SIMPLE}
          description="还没有已梳习题：在知识点梳理屏把习题集同步进来"
        />
      ) : (
        <Space direction="vertical" size={10} style={{ width: '100%' }}>
          <Space size={6} wrap>
            <Select
              size="small"
              allowClear
              aria-label="已梳书"
              style={{ minWidth: 180 }}
              placeholder="全部书"
              value={bookFilter || undefined}
              onChange={(value?: string) => {
                setBookFilter(value ?? '');
                setChapterFilter('');
              }}
              options={bookOptions}
            />
            <Select
              size="small"
              allowClear
              aria-label="已梳章"
              style={{ minWidth: 180 }}
              placeholder="全部章"
              value={chapterFilter || undefined}
              onChange={(value?: string) => setChapterFilter(value ?? '')}
              options={chapterOptions}
            />
          </Space>
          {groups.map(([key, rows]) => (
            <div key={key} data-testid={`curated-group-${key === NO_CHAPTER ? '未标章' : key}`}>
              <Text type="secondary" style={{ fontSize: 12 }}>{key === NO_CHAPTER ? '未标章' : key}</Text>
              <Space direction="vertical" size={10} style={{ width: '100%' }}>
                {rows.map((question) => (
                  <Card
                    key={question.question_id}
                    size="small"
                    type="inner"
                    data-testid={`curated-question-${question.question_id}`}
                    title={(
                      <Space size={4} wrap>
                        <Tag>{labelOf(question) || '未编号'}</Tag>
                        {question.answer_source === 'sibling_book' && <Tag>题解另册</Tag>}
                      </Space>
                    )}
                  >
                    <QuestionCard question={question} onSubmit={submitAttempt} />
                  </Card>
                ))}
              </Space>
            </div>
          ))}
        </Space>
      )}
    </Card>
  );
}
