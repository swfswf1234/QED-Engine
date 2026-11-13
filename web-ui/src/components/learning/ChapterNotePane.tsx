/**
 * 章级批注两段（§6 段①／段②）：本章总结＝章行 `summary`；本章学习导读＝章的导读长文。
 * 本面**只展示**：成品缺位时整段不渲染（零占位句、零生成钮），生成与修改全归知识点梳理屏详情面。
 * 段② 的取数键＝章行 `kp_id`：导读文件在提升时已由 8900 落到数据根 `parsed/<course>/<book>/kp/`，
 * 经本服务读腿直读（`/learn/knowledge-points/{kp_id}/narrative`），运行时不依赖解析服务；
 * 读腿回 `available=false` 或失败只藏正文，不白屏（§8）。
 */
import { useEffect, useState } from 'react';
import { Space, Typography } from 'antd';
import { getPointNarrative } from '../../api/learn';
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
  const kpId = String(chapter?.kp_id ?? '');

  useEffect(() => {
    if (!kpId) {
      setIntro('');
      return undefined;
    }
    let alive = true;
    getPointNarrative(kpId)
      .then((res) => { if (alive) setIntro(res.available ? String(res.content ?? '') : ''); })
      .catch(() => { if (alive) setIntro(''); });
    return () => { alive = false; };
  }, [kpId]);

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
