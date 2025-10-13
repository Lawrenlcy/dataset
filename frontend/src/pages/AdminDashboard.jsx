import React, { useState, useEffect } from 'react';
import { Bell, Package, Users, TrendingUp, AlertTriangle, Check, X, ShoppingCart, User, LogOut } from 'lucide-react';
import { BrutButton, BrutTag, KpiCard, Panel, BrutInput, TOKENS } from '../components/BrutUI';
import { groupEventApi, orderApi, authApi } from '../utils/api';

export default function AdminDashboard() {
  const [auth, setAuth] = useState(null);
  const [phone, setPhone] = useState('13800000001');
  const [password, setPassword] = useState('123456');
  const [loginMessage, setLoginMessage] = useState('');
  const [loading, setLoading] = useState(false);

  const [alerts, setAlerts] = useState([
    { id: 1, product: '有机西红柿', stock: 8, threshold: 10, status: 'pending' },
    { id: 2, product: '新鲜鸡蛋', stock: 5, threshold: 15, status: 'pending' },
    { id: 3, product: '纯牛奶', stock: 3, threshold: 20, status: 'pending' },
  ]);

  const [events, setEvents] = useState([]);
  const [stats, setStats] = useState({
    activeEvents: 0,
    todayOrders: 0,
    weekRevenue: 0,
    lowStockItems: 0,
  });

  useEffect(() => {
    if (auth?.token) {
      loadEvents();
    }
  }, [auth]);

  const loadEvents = async () => {
    if (!auth?.token) return;
    try {
      const data = await groupEventApi.list(auth.token);
      setEvents(data);
      setStats({
        activeEvents: data.filter(e => e.status === '待成团').length,
        todayOrders: data.reduce((sum, e) => sum + e.current_qty, 0),
        weekRevenue: data.reduce((sum, e) => sum + (e.current_qty * e.product?.group_price || 0), 0),
        lowStockItems: alerts.filter(a => a.status === 'pending').length,
      });
    } catch (err) {
      console.error('加载拼单活动失败:', err);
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

  const handleAlert = (id, action) => {
    setAlerts(alerts.map(alert => 
      alert.id === id ? { ...alert, status: action } : alert
    ));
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
      <div className="min-h-screen bg-white flex items-center justify-center p-8">
        <div className="max-w-md w-full">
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
            <BrutButton variant="secondary" onClick={() => window.location.href = '/user'}>
              返回用户中心
            </BrutButton>
            <div className={`p-3 ${TOKENS.borderThick} ${TOKENS.radius} ${TOKENS.shadowSm} bg-white relative hover:shadow-[6px_6px_0_0_#000] transition-all cursor-pointer`}>
              <Bell size={24} />
              <span className={`absolute -top-1 -right-1 w-5 h-5 bg-red-400 ${TOKENS.borderThin} ${TOKENS.radius} flex items-center justify-center text-xs font-black`}>
                {alerts.filter(a => a.status === 'pending').length}
              </span>
            </div>
            <div className={`px-4 py-3 ${TOKENS.borderThick} ${TOKENS.radius} ${TOKENS.shadowSm} bg-white font-bold flex items-center gap-2`}>
              <User size={20} />
              {phone}
            </div>
            <BrutButton variant="secondary" onClick={() => setAuth(null)} className="py-2 px-4">
              <LogOut size={16} className="inline mr-2" />
              登出
            </BrutButton>
          </div>
        </div>
      </header>

      {/* KPI Grid */}
      <div className="grid grid-cols-4 gap-6 mb-8">
        <KpiCard
          icon={Package}
          label="活跃拼单"
          value={stats.activeEvents}
          trend="+12%"
          color={TOKENS.accentYellow}
        />
        <KpiCard
          icon={Users}
          label="今日参团"
          value={stats.todayOrders}
          trend="+8%"
          color={TOKENS.accentCyan}
        />
        <KpiCard
          icon={TrendingUp}
          label="本周销售额"
          value={`¥${(stats.weekRevenue / 1000).toFixed(1)}K`}
          trend="+15%"
          color={TOKENS.accentGreen}
        />
        <KpiCard
          icon={AlertTriangle}
          label="库存预警"
          value={stats.lowStockItems}
          color={TOKENS.danger}
        />
      </div>

      {/* Main Content Grid */}
      <div className="grid grid-cols-3 gap-6 mb-8">
        {/* Alerts Panel */}
        <div className="col-span-2">
          <Panel 
            title="库存预警"
            actions={
              <BrutButton variant="secondary" className="py-2 px-4 text-xs">
                查看全部
              </BrutButton>
            }
          >
            <div className="space-y-3">
              {alerts.map(alert => (
                <div
                  key={alert.id}
                  className={`flex items-center justify-between p-4 ${TOKENS.borderThin} ${TOKENS.radius} ${alert.status === 'pending' ? 'bg-white' : 'bg-gray-100 opacity-60'}`}
                >
                  <div className="flex items-center gap-4 flex-1">
                    <AlertTriangle size={20} className="text-black" />
                    <div>
                      <div className="font-bold text-sm">{alert.product}</div>
                      <div className="font-mono text-xs mt-1">
                        当前库存: <span className="font-black">{alert.stock}</span> / 阈值: {alert.threshold}
                      </div>
                    </div>
                  </div>
                  {alert.status === 'pending' ? (
                    <div className="flex gap-2">
                      <button
                        onClick={() => handleAlert(alert.id, 'resolved')}
                        className={`p-2 bg-cyan-200 ${TOKENS.borderThin} ${TOKENS.radius} hover:shadow-[4px_4px_0_0_#000] transition-all ${TOKENS.focus}`}
                      >
                        <Check size={16} />
                      </button>
                      <button
                        onClick={() => handleAlert(alert.id, 'dismissed')}
                        className={`p-2 bg-white ${TOKENS.borderThin} ${TOKENS.radius} hover:shadow-[4px_4px_0_0_#000] transition-all ${TOKENS.focus}`}
                      >
                        <X size={16} />
                      </button>
                    </div>
                  ) : (
                    <BrutTag color="cyan">已处理</BrutTag>
                  )}
                </div>
              ))}
            </div>
          </Panel>
        </div>

        {/* Quick Actions */}
        <div>
          <Panel title="快速操作">
            <div className="space-y-3">
              <BrutButton className="w-full" onClick={() => window.location.href = '/leader'}>新增商品</BrutButton>
              <BrutButton variant="secondary" className="w-full">团长审核</BrutButton>
              <BrutButton variant="secondary" className="w-full">销量统计</BrutButton>
              <BrutButton variant="secondary" className="w-full">数据导出</BrutButton>
            </div>
          </Panel>
        </div>
      </div>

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
    </div>
  );
}
