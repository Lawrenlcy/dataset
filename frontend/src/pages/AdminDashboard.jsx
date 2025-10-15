import React, { useState, useEffect } from 'react';
import { Bell, Package, Users, TrendingUp, AlertTriangle, Check, X, ShoppingCart, User, LogOut, UserCheck, ArrowLeft, Eye } from 'lucide-react';
import { BrutButton, BrutTag, KpiCard, Panel, BrutInput, TOKENS } from '../components/BrutUI';
import { groupEventApi, orderApi, authApi, leaderApi, alertApi } from '../utils/api';

export default function AdminDashboard() {
  const [auth, setAuth] = useState(null);
  const [phone, setPhone] = useState('13800000001');
  const [password, setPassword] = useState('123456');
  const [loginMessage, setLoginMessage] = useState('');
  const [loading, setLoading] = useState(false);

  const [alerts, setAlerts] = useState([]);
  const [events, setEvents] = useState([]);
  const [stats, setStats] = useState({
    activeEvents: 0,
    todayOrders: 0,
    weekRevenue: 0,
    lowStockItems: 0,
  });
  const [leaderApplications, setLeaderApplications] = useState([]);
  const [showLeaderReview, setShowLeaderReview] = useState(false);
  
  // 详情弹窗状态
  const [showActiveEventsDetail, setShowActiveEventsDetail] = useState(false);
  const [showTodayOrdersDetail, setShowTodayOrdersDetail] = useState(false);
  const [showWeekRevenueDetail, setShowWeekRevenueDetail] = useState(false);
  const [showLowStockDetail, setShowLowStockDetail] = useState(false);

  useEffect(() => {
    if (auth?.token) {
      loadEvents();
      loadLeaderApplications();
      loadAlerts();
    }
  }, [auth]);

  const loadEvents = async () => {
    if (!auth?.token) return;
    try {
      const data = await groupEventApi.list(auth.token);
      setEvents(data);
      
      // 计算今日订单数（今天创建的订单）
      const today = new Date();
      today.setHours(0, 0, 0, 0);
      const todayEvents = data.filter(e => new Date(e.created_at) >= today);
      const todayOrders = todayEvents.reduce((sum, e) => sum + e.current_qty, 0);
      
      // 计算本周销售额（本周创建的订单）
      const weekStart = new Date();
      weekStart.setDate(weekStart.getDate() - weekStart.getDay());
      weekStart.setHours(0, 0, 0, 0);
      const weekEvents = data.filter(e => new Date(e.created_at) >= weekStart);
      const weekRevenue = weekEvents.reduce((sum, e) => sum + (e.current_qty * (e.product?.group_price || 0)), 0);
      
      setStats(prev => ({
        ...prev,
        activeEvents: data.filter(e => e.status === 'pending').length,
        todayOrders,
        weekRevenue,
      }));
    } catch (err) {
      console.error('加载拼单活动失败:', err);
    }
  };

  const loadLeaderApplications = async () => {
    if (!auth?.token) return;
    try {
      const data = await leaderApi.list(auth.token, 'pending');
      setLeaderApplications(data);
    } catch (err) {
      console.error('加载团长申请失败:', err);
    }
  };

  const loadAlerts = async () => {
    if (!auth?.token) return;
    try {
      const data = await alertApi.list(auth.token);
      setAlerts(data);
      setStats(prev => ({
        ...prev,
        lowStockItems: data.filter(a => !a.handled).length,
      }));
    } catch (err) {
      console.error('加载库存预警失败:', err);
    }
  };

  const handleLeaderReview = async (leaderId, approved) => {
    if (!auth?.token) return;
    try {
      await leaderApi.review(leaderId, { approved }, auth.token);
      await loadLeaderApplications();
      setLoginMessage(`${approved ? '已通过' : '已驳回'}团长申请`);
    } catch (err) {
      setLoginMessage(`审核失败: ${err.message}`);
    }
  };

  const handleLogin = async () => {
    setLoading(true);
    try {
      const data = await authApi.login(phone, password);
      setAuth({ token: data.access_token, phone });
      setLoginMessage('Login successful!');
    } catch (err) {
      setLoginMessage(`Login failed: ${err.message}`);
    } finally {
      setLoading(false);
    }
  };

  const handleAlert = async (id) => {
    if (!auth?.token) return;
    try {
      await alertApi.handle(id, auth.token);
      await loadAlerts();
      setLoginMessage('预警已处理');
    } catch (err) {
      setLoginMessage(`处理预警失败: ${err.message}`);
    }
  };

  const getEventStatus = (event) => {
    if (event.status === 'success') return '已成团';
    if (event.status === 'cancelled') return '已取消';
    if (event.current_qty >= event.required_qty) return '待结算';
    return '待成团';
  };

  const getTimeRemaining = (endAt) => {
    const end = new Date(endAt);
    const now = new Date();
    const diff = end - now;
    
    if (diff < 0) return '已结束';
    
    const hours = Math.floor(diff / (1000 * 60 * 60));
    const minutes = Math.floor((diff % (1000 * 60 * 60)) / (1000 * 60));
    
    return `${hours}h ${minutes}m`;
  };

  // 如果未登录，显示登录界面
  if (!auth) {
    return (
      <div className="min-h-screen bg-white p-8">
        <div className="flex justify-end mb-4">
          <BrutButton variant="secondary" onClick={() => window.location.href = '/user'}>
            <ArrowLeft size={16} className="inline mr-2" />
            返回用户中心
          </BrutButton>
        </div>
        <div className="max-w-md w-full mx-auto">
          <Panel title="管理员登录" headerColor={TOKENS.danger}>
            <div className="mb-4">
              <p className="text-sm mb-4">请使用管理员账号登录</p>
            </div>
            <BrutInput
              label="手机号"
              value={phone}
              onChange={setPhone}
              placeholder="13800000001"
            />
            <BrutInput
              label="密码"
              type="password"
              value={password}
              onChange={setPassword}
              placeholder="123456"
            />
            <BrutButton
              onClick={handleLogin}
              disabled={loading}
              className="w-full mb-4"
            >
              {loading ? '登录中...' : '登录'}
            </BrutButton>
            {loginMessage && (
              <div className={`p-3 ${TOKENS.borderThin} ${TOKENS.radius} ${loginMessage.includes('successful') ? 'bg-green-200' : 'bg-red-200'} text-sm font-bold`}>
                {loginMessage}
              </div>
            )}
            <div className="mt-4 text-xs text-gray-600">
              <p>测试账号: 13800000001 / 123456</p>
            </div>
          </Panel>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-white p-8">
      {/* Header */}
      <header className="mb-8">
        <div className="flex items-center justify-between">
          <div>
            <h1 className="font-black text-4xl uppercase mb-2">管理控制台</h1>
            <p className="text-sm font-bold">社区团购拼单系统 v1.0</p>
          </div>
          <div className="flex items-center gap-4">
            <BrutButton 
              onClick={() => setShowLeaderReview(!showLeaderReview)}
              className="py-2 px-4"
            >
              <UserCheck size={16} className="inline mr-2" />
              团长审核 {leaderApplications.length > 0 && `(${leaderApplications.length})`}
            </BrutButton>
            <div className={`p-3 ${TOKENS.borderThick} ${TOKENS.radius} ${TOKENS.shadowSm} bg-white relative hover:shadow-[6px_6px_0_0_#000] transition-all cursor-pointer`}>
              <Bell size={24} />
              <span className={`absolute -top-1 -right-1 w-5 h-5 bg-red-400 ${TOKENS.borderThin} ${TOKENS.radius} flex items-center justify-center text-xs font-black`}>
                {alerts.filter(a => !a.handled).length}
              </span>
            </div>
            <div className={`px-4 py-3 ${TOKENS.borderThick} ${TOKENS.radius} ${TOKENS.shadowSm} bg-white font-bold flex items-center gap-2`}>
              <User size={20} />
              {phone}
            </div>
            <BrutButton variant="secondary" onClick={() => window.location.href = '/user'} className="py-2 px-4">
              <ArrowLeft size={16} className="inline mr-2" />
              返回用户中心
            </BrutButton>
          </div>
        </div>
      </header>

      {/* KPI Grid */}
      <div className="grid grid-cols-4 gap-6 mb-8">
        <div onClick={() => setShowActiveEventsDetail(true)} className="cursor-pointer">
          <KpiCard
            icon={Package}
            label="活跃拼单"
            value={stats.activeEvents}
            color={TOKENS.accentYellow}
          />
        </div>
        <div onClick={() => setShowTodayOrdersDetail(true)} className="cursor-pointer">
          <KpiCard
            icon={Users}
            label="今日参团"
            value={stats.todayOrders}
            color={TOKENS.accentCyan}
          />
        </div>
        <div onClick={() => setShowWeekRevenueDetail(true)} className="cursor-pointer">
          <KpiCard
            icon={TrendingUp}
            label="本周销售额"
            value={`¥${(stats.weekRevenue / 1000).toFixed(1)}K`}
            color={TOKENS.accentGreen}
          />
        </div>
        <div onClick={() => setShowLowStockDetail(true)} className="cursor-pointer">
          <KpiCard
            icon={AlertTriangle}
            label="库存预警"
            value={stats.lowStockItems}
            color={TOKENS.danger}
          />
        </div>
      </div>

      {/* Alerts Panel */}
      <div className="mb-8">
        <Panel 
          title="库存预警"
          actions={
            <BrutButton variant="secondary" className="py-2 px-4 text-xs" onClick={() => setShowLowStockDetail(true)}>
              查看全部
            </BrutButton>
          }
        >
          {alerts.length === 0 ? (
            <div className="text-center py-8 text-gray-500">
              暂无库存预警
            </div>
          ) : (
            <div className="space-y-3">
              {alerts.slice(0, 5).map(alert => (
                <div
                  key={alert.id}
                  className={`flex items-center justify-between p-4 ${TOKENS.borderThin} ${TOKENS.radius} ${!alert.handled ? 'bg-white' : 'bg-gray-100 opacity-60'}`}
                >
                  <div className="flex items-center gap-4 flex-1">
                    <AlertTriangle size={20} className="text-black" />
                    <div>
                      <div className="font-bold text-sm">{alert.product?.name || '未知商品'}</div>
                      <div className="font-mono text-xs mt-1 text-gray-600">
                        {alert.message}
                      </div>
                    </div>
                  </div>
                  {!alert.handled ? (
                    <button
                      onClick={() => handleAlert(alert.id)}
                      className={`p-2 bg-cyan-200 ${TOKENS.borderThin} ${TOKENS.radius} hover:shadow-[4px_4px_0_0_#000] transition-all ${TOKENS.focus}`}
                      title="标记已处理"
                    >
                      <Check size={16} />
                    </button>
                  ) : (
                    <BrutTag color="cyan">已处理</BrutTag>
                  )}
                </div>
              ))}
            </div>
          )}
        </Panel>
      </div>

      {/* Leader Applications Modal */}
      {showLeaderReview && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center p-8 z-50" onClick={() => setShowLeaderReview(false)}>
          <div className={`bg-white ${TOKENS.borderThick} ${TOKENS.radius} ${TOKENS.shadowLg} max-w-4xl w-full max-h-[80vh] overflow-auto`} onClick={e => e.stopPropagation()}>
            <div className={`p-6 ${TOKENS.borderThin} border-t-0 border-l-0 border-r-0 flex items-center justify-between`}>
              <h2 className="text-2xl font-black uppercase">团长申请审核</h2>
              <button onClick={() => setShowLeaderReview(false)} className={`p-2 ${TOKENS.borderThin} ${TOKENS.radius} hover:shadow-[4px_4px_0_0_#000] transition-all`}>
                <X size={20} />
              </button>
            </div>
            <div className="p-6">
              {leaderApplications.length === 0 ? (
                <div className="text-center py-8 text-gray-500">
                  暂无待审核的团长申请
                </div>
              ) : (
                <div className="space-y-4">
                  {leaderApplications.map(app => (
                    <div
                      key={app.id}
                      className={`p-4 ${TOKENS.borderThick} ${TOKENS.radius} bg-white hover:shadow-[6px_6px_0_0_#000] transition-all`}
                    >
                      <div className="flex items-start justify-between mb-3">
                        <div className="flex items-center gap-3 flex-1">
                          <div className={`p-3 ${TOKENS.borderThin} ${TOKENS.radius} bg-yellow-200`}>
                            <UserCheck size={24} />
                          </div>
                          <div className="flex-1">
                            <h3 className="font-black text-lg">{app.name}</h3>
                            <div className="text-sm text-gray-600 mt-1">
                              手机号: {app.user?.phone || '未知'}
                            </div>
                            <div className="text-xs text-gray-500 mt-1">
                              申请时间: {new Date(app.created_at).toLocaleString()}
                            </div>
                          </div>
                        </div>
                        <BrutTag color="yellow">待审核</BrutTag>
                      </div>

                      <div className="flex gap-2">
                        <BrutButton
                          onClick={() => handleLeaderReview(app.id, true)}
                          className="flex-1"
                        >
                          <Check size={16} className="inline mr-2" />
                          通过申请
                        </BrutButton>
                        <BrutButton
                          variant="secondary"
                          onClick={() => handleLeaderReview(app.id, false)}
                          className="flex-1"
                        >
                          <X size={16} className="inline mr-2" />
                          驳回申请
                        </BrutButton>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        </div>
      )}

      {/* Events Table */}
      <Panel title="近期拼单活动">
        <div className={`${TOKENS.borderThin} ${TOKENS.radius} overflow-hidden`}>
          <table className="w-full">
            <thead>
              <tr className="bg-black text-white">
                <th className={`text-left p-4 font-black uppercase text-xs ${TOKENS.borderThin} border-t-0 border-l-0`}>商品名称</th>
                <th className={`text-left p-4 font-black uppercase text-xs ${TOKENS.borderThin} border-t-0 border-l-0`}>团长</th>
                <th className={`text-left p-4 font-black uppercase text-xs ${TOKENS.borderThin} border-t-0 border-l-0`}>进度</th>
                <th className={`text-left p-4 font-black uppercase text-xs ${TOKENS.borderThin} border-t-0 border-l-0`}>状态</th>
                <th className={`text-left p-4 font-black uppercase text-xs ${TOKENS.borderThin} border-t-0 border-l-0 border-r-0`}>剩余时间</th>
              </tr>
            </thead>
            <tbody>
              {events.slice(0, 10).map((event, idx) => (
                <tr key={event.id} className={idx % 2 === 0 ? 'bg-white' : 'bg-gray-50'}>
                  <td className={`p-4 font-bold text-sm ${TOKENS.borderThin} border-l-0`}>
                    {event.product?.name || '未知商品'}
                  </td>
                  <td className={`p-4 text-sm ${TOKENS.borderThin} border-l-0`}>
                    {event.leader?.nickname || `ID ${event.leader_id}`}
                  </td>
                  <td className={`p-4 ${TOKENS.borderThin} border-l-0`}>
                    <div className="flex items-center gap-2">
                      <div className={`flex-1 h-2 ${TOKENS.borderThin} ${TOKENS.radius} bg-white overflow-hidden`}>
                        <div
                          className="h-full bg-black"
                          style={{ width: `${Math.min((event.current_qty / event.required_qty) * 100, 100)}%` }}
                        />
                      </div>
                      <span className="font-mono text-xs font-bold">
                        {event.current_qty}/{event.required_qty}
                      </span>
                    </div>
                  </td>
                  <td className={`p-4 ${TOKENS.borderThin} border-l-0`}>
                    <BrutTag color={event.status === 'success' ? 'cyan' : 'yellow'}>
                      {getEventStatus(event)}
                    </BrutTag>
                  </td>
                  <td className={`p-4 font-mono text-xs ${TOKENS.borderThin} border-l-0 border-r-0`}>
                    {getTimeRemaining(event.end_at)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Panel>

      {/* Detail Modals */}
      {/* Active Events Detail */}
      {showActiveEventsDetail && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center p-8 z-50" onClick={() => setShowActiveEventsDetail(false)}>
          <div className={`bg-white ${TOKENS.borderThick} ${TOKENS.radius} ${TOKENS.shadowLg} max-w-4xl w-full max-h-[80vh] overflow-auto`} onClick={e => e.stopPropagation()}>
            <div className={`p-6 ${TOKENS.borderThin} border-t-0 border-l-0 border-r-0 flex items-center justify-between`}>
              <h2 className="text-2xl font-black uppercase">活跃拼单详情</h2>
              <button onClick={() => setShowActiveEventsDetail(false)} className={`p-2 ${TOKENS.borderThin} ${TOKENS.radius} hover:shadow-[4px_4px_0_0_#000] transition-all`}>
                <X size={20} />
              </button>
            </div>
            <div className="p-6">
              {events.filter(e => e.status === 'pending').length === 0 ? (
                <div className="text-center py-8 text-gray-500">暂无活跃拼单</div>
              ) : (
                <div className="space-y-4">
                  {events.filter(e => e.status === 'pending').map(event => (
                    <div key={event.id} className={`p-4 ${TOKENS.borderThick} ${TOKENS.radius} bg-white hover:shadow-[6px_6px_0_0_#000] transition-all`}>
                      <div className="flex items-center justify-between mb-3">
                        <div className="flex items-center gap-3">
                          <div className={`p-3 ${TOKENS.borderThin} ${TOKENS.radius} bg-yellow-200`}>
                            <Package size={24} />
                          </div>
                          <div>
                            <h3 className="font-black text-lg">{event.product?.name || '未知商品'}</h3>
                            <div className="text-sm text-gray-600">团长: {event.leader?.nickname || `ID ${event.leader_id}`}</div>
                          </div>
                        </div>
                        <BrutTag color="yellow">{getEventStatus(event)}</BrutTag>
                      </div>
                      <div className="flex items-center gap-2 mb-2">
                        <div className={`flex-1 h-3 ${TOKENS.borderThin} ${TOKENS.radius} bg-white overflow-hidden`}>
                          <div className="h-full bg-black" style={{ width: `${Math.min((event.current_qty / event.required_qty) * 100, 100)}%` }} />
                        </div>
                        <span className="font-mono text-sm font-bold">{event.current_qty}/{event.required_qty}</span>
                      </div>
                      <div className="text-sm text-gray-600">剩余时间: {getTimeRemaining(event.end_at)}</div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        </div>
      )}

      {/* Today Orders Detail */}
      {showTodayOrdersDetail && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center p-8 z-50" onClick={() => setShowTodayOrdersDetail(false)}>
          <div className={`bg-white ${TOKENS.borderThick} ${TOKENS.radius} ${TOKENS.shadowLg} max-w-4xl w-full max-h-[80vh] overflow-auto`} onClick={e => e.stopPropagation()}>
            <div className={`p-6 ${TOKENS.borderThin} border-t-0 border-l-0 border-r-0 flex items-center justify-between`}>
              <h2 className="text-2xl font-black uppercase">今日参团详情</h2>
              <button onClick={() => setShowTodayOrdersDetail(false)} className={`p-2 ${TOKENS.borderThin} ${TOKENS.radius} hover:shadow-[4px_4px_0_0_#000] transition-all`}>
                <X size={20} />
              </button>
            </div>
            <div className="p-6">
              {(() => {
                const today = new Date();
                today.setHours(0, 0, 0, 0);
                const todayEvents = events.filter(e => new Date(e.created_at) >= today);
                return todayEvents.length === 0 ? (
                  <div className="text-center py-8 text-gray-500">今日暂无参团记录</div>
                ) : (
                  <div className="space-y-4">
                    {todayEvents.map(event => (
                      <div key={event.id} className={`p-4 ${TOKENS.borderThick} ${TOKENS.radius} bg-white hover:shadow-[6px_6px_0_0_#000] transition-all`}>
                        <div className="flex items-center justify-between">
                          <div className="flex items-center gap-3">
                            <div className={`p-3 ${TOKENS.borderThin} ${TOKENS.radius} bg-cyan-200`}>
                              <Users size={24} />
                            </div>
                            <div>
                              <h3 className="font-black text-lg">{event.product?.name || '未知商品'}</h3>
                              <div className="text-sm text-gray-600">参团人数: {event.current_qty} 人</div>
                            </div>
                          </div>
                          <div className="text-right">
                            <div className="font-black text-lg">¥{((event.product?.group_price || 0) * event.current_qty).toFixed(2)}</div>
                            <div className="text-sm text-gray-600">{new Date(event.created_at).toLocaleTimeString()}</div>
                          </div>
                        </div>
                      </div>
                    ))}
                  </div>
                );
              })()}
            </div>
          </div>
        </div>
      )}

      {/* Week Revenue Detail */}
      {showWeekRevenueDetail && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center p-8 z-50" onClick={() => setShowWeekRevenueDetail(false)}>
          <div className={`bg-white ${TOKENS.borderThick} ${TOKENS.radius} ${TOKENS.shadowLg} max-w-4xl w-full max-h-[80vh] overflow-auto`} onClick={e => e.stopPropagation()}>
            <div className={`p-6 ${TOKENS.borderThin} border-t-0 border-l-0 border-r-0 flex items-center justify-between`}>
              <h2 className="text-2xl font-black uppercase">本周销售额详情</h2>
              <button onClick={() => setShowWeekRevenueDetail(false)} className={`p-2 ${TOKENS.borderThin} ${TOKENS.radius} hover:shadow-[4px_4px_0_0_#000] transition-all`}>
                <X size={20} />
              </button>
            </div>
            <div className="p-6">
              {(() => {
                const weekStart = new Date();
                weekStart.setDate(weekStart.getDate() - weekStart.getDay());
                weekStart.setHours(0, 0, 0, 0);
                const weekEvents = events.filter(e => new Date(e.created_at) >= weekStart);
                const totalRevenue = weekEvents.reduce((sum, e) => sum + (e.current_qty * (e.product?.group_price || 0)), 0);
                return weekEvents.length === 0 ? (
                  <div className="text-center py-8 text-gray-500">本周暂无销售记录</div>
                ) : (
                  <>
                    <div className={`p-6 ${TOKENS.borderThick} ${TOKENS.radius} bg-green-100 mb-6`}>
                      <div className="text-center">
                        <div className="text-sm text-gray-600 mb-2">本周总销售额</div>
                        <div className="font-black text-4xl">¥{totalRevenue.toFixed(2)}</div>
                        <div className="text-sm text-gray-600 mt-2">共 {weekEvents.length} 笔订单</div>
                      </div>
                    </div>
                    <div className="space-y-4">
                      {weekEvents.map(event => (
                        <div key={event.id} className={`p-4 ${TOKENS.borderThick} ${TOKENS.radius} bg-white hover:shadow-[6px_6px_0_0_#000] transition-all`}>
                          <div className="flex items-center justify-between">
                            <div className="flex items-center gap-3">
                              <div className={`p-3 ${TOKENS.borderThin} ${TOKENS.radius} bg-green-200`}>
                                <TrendingUp size={24} />
                              </div>
                              <div>
                                <h3 className="font-black text-lg">{event.product?.name || '未知商品'}</h3>
                                <div className="text-sm text-gray-600">单价: ¥{(event.product?.group_price || 0).toFixed(2)} × {event.current_qty}</div>
                              </div>
                            </div>
                            <div className="text-right">
                              <div className="font-black text-lg">¥{((event.product?.group_price || 0) * event.current_qty).toFixed(2)}</div>
                              <div className="text-sm text-gray-600">{new Date(event.created_at).toLocaleDateString()}</div>
                            </div>
                          </div>
                        </div>
                      ))}
                    </div>
                  </>
                );
              })()}
            </div>
          </div>
        </div>
      )}

      {/* Low Stock Detail */}
      {showLowStockDetail && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center p-8 z-50" onClick={() => setShowLowStockDetail(false)}>
          <div className={`bg-white ${TOKENS.borderThick} ${TOKENS.radius} ${TOKENS.shadowLg} max-w-4xl w-full max-h-[80vh] overflow-auto`} onClick={e => e.stopPropagation()}>
            <div className={`p-6 ${TOKENS.borderThin} border-t-0 border-l-0 border-r-0 flex items-center justify-between`}>
              <h2 className="text-2xl font-black uppercase">库存预警详情</h2>
              <button onClick={() => setShowLowStockDetail(false)} className={`p-2 ${TOKENS.borderThin} ${TOKENS.radius} hover:shadow-[4px_4px_0_0_#000] transition-all`}>
                <X size={20} />
              </button>
            </div>
            <div className="p-6">
              {alerts.length === 0 ? (
                <div className="text-center py-8 text-gray-500">暂无库存预警</div>
              ) : (
                <div className="space-y-4">
                  {alerts.map(alert => (
                    <div key={alert.id} className={`p-4 ${TOKENS.borderThick} ${TOKENS.radius} ${!alert.handled ? 'bg-white' : 'bg-gray-100'} hover:shadow-[6px_6px_0_0_#000] transition-all`}>
                      <div className="flex items-center justify-between">
                        <div className="flex items-center gap-3">
                          <div className={`p-3 ${TOKENS.borderThin} ${TOKENS.radius} ${!alert.handled ? 'bg-red-200' : 'bg-gray-200'}`}>
                            <AlertTriangle size={24} />
                          </div>
                          <div>
                            <h3 className="font-black text-lg">{alert.product?.name || '未知商品'}</h3>
                            <div className="text-sm text-gray-600">{alert.message}</div>
                            <div className="text-xs text-gray-500 mt-1">{new Date(alert.created_at).toLocaleString()}</div>
                          </div>
                        </div>
                        <div className="flex items-center gap-2">
                          {!alert.handled ? (
                            <>
                              <BrutTag color="red">未处理</BrutTag>
                              <button onClick={() => handleAlert(alert.id)} className={`p-2 bg-cyan-200 ${TOKENS.borderThin} ${TOKENS.radius} hover:shadow-[4px_4px_0_0_#000] transition-all ${TOKENS.focus}`} title="标记已处理">
                                <Check size={16} />
                              </button>
                            </>
                          ) : (
                            <BrutTag color="cyan">已处理</BrutTag>
                          )}
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
