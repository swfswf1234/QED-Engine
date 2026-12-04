/**
 * 知识探索·课程层章节链视图（承载页面＝Knowledge.tsx 单页；本视图是被替换进主体的那一段）
 * 口径正本：docs/plans/2026-12-04-req192-knowledge-graph-prototype-implement.md
 * - 章从左到右成一条链；章内知识点按学习顺序从上到下；默认折叠，点章头展开
 * - 不画连线（用户 2026-12-04 裁决）：知识点关系只进悬停卡
 * - 课程名行＝本视图唯一标题（《课程名》＋介绍），只显一处不与图区重复
 * - 零写面：候选确认/驳回/登记归工作台批注闭环，本视图不请求候选池
 * - 读量如实（REQ-147 W2）：只在服务端 `truncated=true` 时出一行载入数／全量数
 */
import { useEffect, useMemo } from 'react';
import { Alert, Button, Spin, Typography } from 'antd';
import CourseChain from '../components/CourseChain';
import { courseChainLayout } from '../components/courseChainLayout';
import { useCourseKnowledgeStore } from '../stores/courseKnowledge';
import '../knowledge.css';

const { Title, Text, Paragraph } = Typography;

export default function CourseKnowledge({ courseId }: { courseId: string }) {
  const course = useCourseKnowledgeStore((s) => s.course);
  const rows = useCourseKnowledgeStore((s) => s.rows);
  const total = useCourseKnowledgeStore((s) => s.total);
  const truncated = useCourseKnowledgeStore((s) => s.truncated);
  const loading = useCourseKnowledgeStore((s) => s.loading);
  const error = useCourseKnowledgeStore((s) => s.error);
  const notFound = useCourseKnowledgeStore((s) => s.notFound);
  const fetchCourse = useCourseKnowledgeStore((s) => s.fetchCourse);

  useEffect(() => {
    if (courseId) void fetchCourse(courseId);
  }, [courseId, fetchCourse]);

  const layout = useMemo(() => courseChainLayout(rows, {}), [rows]);

  return (
    <div className="kn-course">
      <Title level={4} className="kn-course-name">《{course?.name ?? courseId}》</Title>
      {course?.description && (
        <Paragraph className="kn-course-desc">{course.description}</Paragraph>
      )}

      {error && (
        <Alert
          type="warning"
          showIcon
          className="kn-alert"
          message={notFound ? '课程不存在或已下线' : '知识点数据不可达'}
          description={notFound ? '可通过上方面包屑返回知识探索，或换一门课程。' : error}
          action={notFound ? undefined : <Button size="small" onClick={() => void fetchCourse(courseId)}>重试</Button>}
        />
      )}

      {/* 读量封顶只在真触顶时说一句（REQ-147 W2）：图上的行数是载入数，不等于该课全量 */}
      {!error && truncated && (
        <Paragraph className="kn-course-note">
          {`该课程共 ${total} 条知识点，本次只载入 ${rows.length} 条——图只画到载入的部分，缺的不是没登记的知识点。`}
        </Paragraph>
      )}

      {!error && (loading && rows.length === 0 ? (
        <div className="kn-spin"><Spin /></div>
      ) : layout.chapters.length > 0 ? (
        <CourseChain rows={rows} />
      ) : (
        <div className="kn-empty">
          <Text>该课程暂无已整理知识点</Text>
        </div>
      ))}
    </div>
  );
}
