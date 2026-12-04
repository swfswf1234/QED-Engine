/**
 * 主界面（QED-Engine 学习中心，`#/`）
 * 口径正本：docs/plans/2026-12-04-req192-learning-center-four-screens-redesign.md
 * 版式（原型确认）：左竖栏 lockup + hero + 三入口卡 + 暖白纸底细网格
 * - 三卡各指一面：知识探索 → #/knowledge，课程学习 → #/learn，课后练习 → #/practice
 * - 一句话文案取总册三条入口（`help/sections.ts` 单一事实源，卡片与手册不漂移）
 * - 零后台痕迹：不展示任何服务状态
 */
import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import HelpModal from '../components/HelpModal';
import QedHeader from '../components/QedHeader';
import { AdminEntryButton } from '../components/AppHeader';
import { HELP_PAGES } from '../help/sections';
import '../design/tokens.css';
import './home.css';

interface Entrance {
  key: string;
  page: string;
  title: string;
  href: string;
  id: string;
  mark: string;
  desc: string;
}

const ENTRANCE_META = [
  { key: 'explore', page: 'knowledge', title: '知识探索', href: '/knowledge', id: 'ENT-01 / EXPLORE', mark: '⊕' },
  { key: 'course', page: 'course', title: '课程学习', href: '/learn', id: 'ENT-02 / COURSE', mark: '∫' },
  { key: 'quiz', page: 'practice', title: '课后练习', href: '/practice', id: 'ENT-03 / PRACTICE', mark: '∑' },
] as const;

const ENTRANCES: Entrance[] = ENTRANCE_META.map((entry) => ({
  ...entry,
  desc: HELP_PAGES.center.entries?.find((e) => e.page === entry.page)?.desc ?? '',
}));

const RAIL_STEPS = ['OVERVIEW', 'EXPLORE', 'COURSE', 'PRACTICE'];

export default function Home() {
  const [helpOpen, setHelpOpen] = useState(false);
  const navigate = useNavigate();

  return (
    <div className="qed-paper qed-grid home">
      <QedHeader
        status={<>SYS.001 / <span className="qed-sq is-live" aria-hidden="true" /> ONLINE</>}
        actions={
          <>
            <button type="button" className="qed-hbtn" onClick={() => setHelpOpen(true)}>使用手册</button>
            <AdminEntryButton />
          </>
        }
      />

      <main className="home-main">
        <div className="home-split">
          <aside className="qed-rail" aria-label="学习中心导航">
            <div className="qed-rail-title">LEARNING / CENTER</div>
            <div className="qed-rail-num">01</div>
            {RAIL_STEPS.map((step, i) => (
              <div key={step} className={`qed-rail-step${i === 0 ? ' is-on' : ''}`}>
                <span className="qed-sq" aria-hidden="true" />
                {step}
              </div>
            ))}
          </aside>

          <div className="home-content">
            <span className="qed-tag">QED / ENTRY</span>
            <h1 className="home-hero-title">从公理到证明</h1>
            <p className="home-hero-desc">
              重构数学认知边界。从高等数学起步，逐步构建你的个人图书馆。
            </p>
            <div className="home-hero-meta">
              <span className="qed-sq is-signal" aria-hidden="true" />
              <span>EST. AUG 03 2026</span>
              <span className="home-sep">/</span>
              <span>LIBRARY · ENTRY 001</span>
            </div>

            <div className="home-ents">
              {ENTRANCES.map((e) => (
                <button
                  key={e.key}
                  type="button"
                  className="qed-ent"
                  onClick={() => navigate(e.href)}
                >
                  <span className="qed-sq is-live qed-ent-sq" aria-hidden="true" />
                  <span className="qed-ent-id">{e.id}</span>
                  <span className="qed-ent-mark" aria-hidden="true">{e.mark}</span>
                  <span className="qed-ent-title" role="heading" aria-level={2}>{e.title}</span>
                  <span className="qed-ent-desc">{e.desc}</span>
                </button>
              ))}
            </div>
          </div>
        </div>
        <div className="home-powered">POWERED BY QED-ENGINE</div>
      </main>

      <HelpModal open={helpOpen} onClose={() => setHelpOpen(false)} page="center" />
    </div>
  );
}
