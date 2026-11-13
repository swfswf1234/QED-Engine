/**
 * 章级批注两段（§6 段①／段②）：本章总结＝章行 `summary`；本章学习导读＝章的导读长文。
 * 本面**只展示**：成品缺位时整段不渲染（零占位句、零生成钮），生成与修改全归知识点梳理屏详情面。
 * 段② 的取数键与门同为章行提升锚 `from_detail_id`——锚空即整段不出现；读腿回 `exists=false`
 * 或失败只藏正文，不白屏（§8）。
 */
import { useEffect, useState } from 'react';
import { Space, Typography } from 'antd';
import { getKpNarrative } from '../../api/kp';
import { renderInlineMath } from '../parsing/blocks';
import { chapterOf, chapterOfUnit, useLearnWorkbenchStore } from '../../stores/learnWorkbench';

const { Text } = Typography;

export default function ChapterNotePane() {
  const chapters = useLearnWorkbenchStore((s) => s.chapters);
  const selected = useLearnWorkbenchStore((s) => s.selected);
  const selectedPoint = useLearnWorkbenchStore((s) => s.selectedPoint);
  const [intro, setIntro] = useState('');

  const chapter = selected
    ? (selected.kind === 'point'
      ? chapterOfUnit(chapters, selectedPoint)
      : chapterOf(chapters, selected.kpId))
    : null;
  const anchor = String(chapter?.from_detail_id ?? '');

  useEffect(() => {
    if (!anchor) {
      setIntro('');
      return undefined;
    }
    let alive = true;
    getKpNarrative(anchor)
      .then((res) => { if (alive) setIntro(res.exists ? String(res.content ?? '') : ''); })
      .catch(() => { if (alive) setIntro(''); });
    return () => { alive = false; };
  }, [anchor]);

  if (!chapter) return null;
  const summary = chapter.summary?.trim() ?? '';
  if (!summary && !intro) return null;

  return (
    <Space direction="vertical" size={10} style={{ width: '100%' }} data-testid="chapter-note-pane">
      {summary && (
        <>
          <Text strong style={{ fontSize: 13 }}>本章总结</Text>
          <div
            data-testid="chapter-summary"
            style={{ fontSize: 12, lineHeight: 1.7 }}
            dangerouslySetInnerHTML={{ __html: renderInlineMath(summary) }}
          />
        </>
      )}
      {intro && (
        <>
          <Text strong style={{ fontSize: 13 }}>本章学习导读</Text>
          <div
            data-testid="chapter-intro"
            style={{ fontSize: 12, lineHeight: 1.7, whiteSpace: 'pre-wrap' }}
            dangerouslySetInnerHTML={{ __html: renderInlineMath(intro) }}
          />
        </>
      )}
    </Space>
  );
}
