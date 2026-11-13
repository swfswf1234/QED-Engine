/**
 * 条级批注段（§6 段③）：知识点总结＝该 point 行的 `summary`。
 * 只在选中知识点时出现；本面**只展示**——成品缺位时整段不渲染（零占位句、零生成钮），
 * 生成与修改全归知识点梳理屏详情面。
 * 原「详解」（主表 `angles`）与「长文正文」读腿、「提问」输入位随 REQ-144 W5 退出本面。
 */
import { Space, Typography } from 'antd';
import { renderInlineMath } from '../parsing/blocks';
import { useLearnWorkbenchStore } from '../../stores/learnWorkbench';

const { Text } = Typography;

export default function AnnotationPane() {
  const selected = useLearnWorkbenchStore((s) => s.selected);
  const selectedPoint = useLearnWorkbenchStore((s) => s.selectedPoint);

  if (selected?.kind !== 'point' || !selectedPoint) return null;
  const summary = selectedPoint.summary?.trim() ?? '';
  if (!summary) return null;

  return (
    <Space direction="vertical" size={6} style={{ width: '100%' }} data-testid="point-note-pane">
      <Text strong style={{ fontSize: 13 }}>知识点总结</Text>
      <div
        data-testid="point-summary"
        style={{ fontSize: 12, lineHeight: 1.7 }}
        dangerouslySetInnerHTML={{ __html: renderInlineMath(summary) }}
      />
    </Space>
  );
}
