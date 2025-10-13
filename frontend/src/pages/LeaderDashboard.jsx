import React, { useState, useEffect } from 'react';
import { Plus, Calendar, Package, Users, ArrowLeft } from 'lucide-react';
import { BrutButton, BrutTag, Panel, BrutInput, BrutCard, TOKENS } from '../components/BrutUI';
import ProductSearch from '../components/ProductSearch';
import { authApi, groupEventApi, catalogApi, leaderApi } from '../utils/api';

export default function LeaderDashboard() {
  const [auth, setAuth] = useState(null);
  const [phone, setPhone] = useState('18800000001');
  const [password, setPassword] = useState('123456');
  const [products, setProducts] = useState([]);
  const [myEvents, setMyEvents] = useState([]);
  const [message, setMessage] = useState('');
  const [showCreateForm, setShowCreateForm] = useState(false);
  const [loading, setLoading] = useState(false);
  const [showRegister, setShowRegister] = useState(false);
  const [confirmPassword, setConfirmPassword] = useState('');
  const [registerNickname, setRegisterNickname] = useState('');
  const [leaderProfile, setLeaderProfile] = useState(null);
  const [profileLoading, setProfileLoading] = useState(false);
  const [applicationMessage, setApplicationMessage] = useState('');

  const [newEvent, setNewEvent] = useState({
    product_id: '',
    product_name: '',
    required_qty: 10,
    duration_hours: 24,
  });
  const [showCreateProduct, setShowCreateProduct] = useState(false);
  const [newProduct, setNewProduct] = useState({
    name: '',
    category_id: 6,
    price: 0,
    group_price: 0,
    stock: 100,
  });
  const [applyForm, setApplyForm] = useState({
    name: '',
    id_card: '',
    bank_account: '',
  });

  useEffect(() => {
    if (auth?.token) {
      loadLeaderProfile(auth.token);
    } else {
      setLeaderProfile(null);
    }
  }, [auth?.token]);

  useEffect(() => {
    if (auth?.token && leaderProfile?.status === 'approved') {
      loadProducts();
      loadMyEvents();
    } else {
      setMyEvents([]);
    }
  }, [auth?.token, leaderProfile?.status]);

  useEffect(() => {
    if (leaderProfile) {
      setApplyForm({
        name: leaderProfile.name || '',
        id_card: leaderProfile.id_card || '',
        bank_account: leaderProfile.bank_account || '',
      });
    } else {
      setApplyForm({ name: '', id_card: '', bank_account: '' });
    }
  }, [leaderProfile]);

  useEffect(() => {
    if (!auth) return;
    if (!leaderProfile) {
      setMessage('请提交团长申请信息');
    } else if (leaderProfile.status === 'pending') {
      setMessage('申请审核中，请耐心等待');
    } else if (leaderProfile.status === 'rejected') {
      setMessage('申请已被驳回，请修改后重新提交');
    } else if (leaderProfile.status === 'approved') {
      setMessage('登录成功');
    }
  }, [leaderProfile, auth]);

  const loadLeaderProfile = async (token) => {
    setProfileLoading(true);
    try {
      const data = await leaderApi.me(token);
      setLeaderProfile(data);
      return data;
    } catch (err) {
      const msg = err?.message || '';
      if (msg && (msg.toLowerCase().includes('not found') || msg.includes('未')))
        setLeaderProfile(null);
      else
        setMessage(`加载团长信息失败: ${err.message}`);
      return null;
    } finally {
      setProfileLoading(false);
    }
  };

  const refreshLeaderProfile = async () => {
    if (!auth?.token) return null;
    return loadLeaderProfile(auth.token);
  };

  const loadProducts = async () => {
    try {
      const data = await catalogApi.list();
      setProducts(data.filter(p => p.status === 'on'));
    } catch (err) {
      setMessage(`加载商品失败: ${err.message}`);
    }
  };

  const loadMyEvents = async () => {
    if (!auth?.token || leaderProfile?.status !== 'approved') return;
    try {
      const data = await groupEventApi.list(auth.token);
      // 为每个活动加载订单信息
      const eventsWithOrders = await Promise.all(
        data.map(async (event) => {
          try {
            const orders = await groupEventApi.getOrders(event.id, auth.token);
            return { ...event, orders: orders || [] };
          } catch {
            return { ...event, orders: [] };
          }
        })
      );
      setMyEvents(eventsWithOrders);
    } catch (err) {
      setMessage(`加载活动失败: ${err.message}`);
    }
  };

  const handleLogin = async () => {
    setLoading(true);
    try {
      const data = await authApi.login(phone, password);
      setAuth({ token: data.access_token, phone });
      setMessage('登录成功');
    } catch (err) {
      setMessage(`登录失败: ${err.message}`);
    } finally {
      setLoading(false);
    }
  };

  const handleCreateProduct = async () => {
    if (!auth) {
      setMessage('请先登录');
      return;
    }

    if (!newProduct.name || !newProduct.price || !newProduct.group_price) {
      setMessage('请填写完整的商品信息');
      return;
    }

    setLoading(true);
    try {
      const response = await fetch('/api/v1/catalog/products', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${auth.token}`,
        },
        body: JSON.stringify(newProduct),
      });

      if (!response.ok) {
        throw new Error('创建商品失败');
      }

      const product = await response.json();
      setMessage(`商品创建成功: ${product.name}`);
      setShowCreateProduct(false);
      setNewEvent({ 
        ...newEvent, 
        product_id: product.id,
        product_name: product.name 
      });
      await loadProducts();
    } catch (err) {
      setMessage(`创建商品失败: ${err.message}`);
    } finally {
      setLoading(false);
    }
  };

  const handleCreateEvent = async () => {
    if (!auth) {
      setMessage('请先登录');
      return;
    }
    
    if (!newEvent.product_id) {
      setMessage('请选择商品');
      return;
    }

    setLoading(true);
    try {
      // 计算开始和结束时间
      const startAt = new Date();
      const endAt = new Date(startAt.getTime() + newEvent.duration_hours * 60 * 60 * 1000);
      
      const eventData = {
        product_id: parseInt(newEvent.product_id),
        required_qty: parseInt(newEvent.required_qty),
        limit_per_user: 5,
        start_at: startAt.toISOString(),
        end_at: endAt.toISOString(),
      };
      
      await groupEventApi.create(eventData, auth.token);
      setMessage('创建拼单成功');
      setShowCreateForm(false);
      setShowCreateProduct(false);
      setNewEvent({ product_id: '', product_name: '', required_qty: 10, duration_hours: 24 });
      loadMyEvents();
    } catch (err) {
      setMessage(`创建失败: ${err.message}`);
    } finally {
      setLoading(false);
    }
  };

  const getEventStatus = (event) => {
    if (event.status === 'success') return { text: '已成团', color: 'green' };
    if (event.status === 'cancelled') return { text: '已取消', color: 'red' };
    if (event.status === 'failed') return { text: '拼团失败', color: 'red' };
    return { text: '进行中', color: 'yellow' };
  };

  const getProgress = (event) => {
    return Math.min((event.current_qty / event.required_qty) * 100, 100);
  };

  return (
    <div className="min-h-screen bg-white p-8">
      {/* Header */}
      <header className="mb-8">
        <div className="flex items-center justify-between">
          <div>
            <h1 className="font-black text-4xl uppercase mb-2">团长中心</h1>
            <p className="text-sm font-bold">创建拼单 · 管理活动</p>
          </div>
          <BrutButton variant="secondary" onClick={() => window.location.href = '/user'}>
            <ArrowLeft size={16} className="inline mr-2" />
            返回用户中心
          </BrutButton>
        </div>
      </header>

      {/* Login/Register Section */}
      {!auth ? (
        <div className="max-w-md mx-auto mt-16">
          {!showRegister ? (
            <Panel title="团长登录" headerColor={TOKENS.accentYellow}>
              <BrutInput
                label="手机号"
                value={phone}
                onChange={setPhone}
                placeholder="请输入手机号"
              />
              <BrutInput
                label="密码"
                type="password"
                value={password}
                onChange={setPassword}
                placeholder="请输入密码"
              />
              <BrutButton onClick={handleLogin} disabled={loading} className="w-full mb-4">
                登录
              </BrutButton>
              <div className="text-center mt-4">
                <button 
                  onClick={() => setShowRegister(true)}
                  className="text-sm font-bold underline hover:text-yellow-600"
                >
                  没有账号？点击注册成为团长
                </button>
              </div>
              {message && (
                <div className={`p-3 mt-4 ${TOKENS.borderThin} ${TOKENS.radius} bg-yellow-100 text-sm font-bold`}>
                  {message}
                </div>
              )}
            </Panel>
          ) : (
            <Panel title="注册成为团长" headerColor={TOKENS.accentGreen}>
              <BrutInput
                label="姓名"
                value={registerNickname}
                onChange={setRegisterNickname}
                placeholder="请输入您的姓名"
              />
              <BrutInput
                label="手机号"
                value={phone}
                onChange={setPhone}
                placeholder="请输入手机号"
              />
              <BrutInput
                label="密码"
                type="password"
                value={password}
                onChange={setPassword}
                placeholder="请输入密码（至少6位）"
              />
              <BrutInput
                label="确认密码"
                type="password"
                value={confirmPassword}
                onChange={setConfirmPassword}
                placeholder="请再次输入密码"
              />
              <div className={`mb-4 p-3 ${TOKENS.borderThin} ${TOKENS.radius} bg-blue-50 text-sm`}>
                <strong className="block mb-2">注意事项：</strong>
                <ul className="list-disc list-inside space-y-1">
                  <li>注册后需要等待管理员审核</li>
                  <li>审核通过后才能创建拼单活动</li>
                  <li>请确保手机号真实有效</li>
                </ul>
              </div>
              <BrutButton 
                onClick={async () => {
                  if (!registerNickname || !phone || !password) {
                    setMessage('请填写完整信息');
                    return;
                  }
                  if (password.length < 6) {
                    setMessage('密码至少6位');
                    return;
                  }
                  if (password !== confirmPassword) {
                    setMessage('两次密码不一致');
                    return;
                  }
                  setLoading(true);
                  try {
                    // 1. 注册用户账号
                    await authApi.register({ phone, password, nickname: registerNickname });
                    // 2. 登录
                    const loginData = await authApi.login(phone, password);
                    setAuth({ token: loginData.access_token, phone });
                    // 3. 提交团长申请
                    await leaderApi.apply({ 
                      name: registerNickname,
                      id_card: '000000000000000000'
                    }, loginData.access_token);
                    setMessage('已提交注册，等待管理员审核');
                    setShowRegister(false);
                    await loadLeaderProfile(loginData.access_token);
                  } catch (err) {
                    setMessage(`注册失败: ${err.message}`);
                  } finally {
                    setLoading(false);
                  }
                }}
                disabled={loading} 
                className="w-full mb-4"
              >
                注册
              </BrutButton>
              <div className="text-center mt-4">
                <button 
                  onClick={() => setShowRegister(false)}
                  className="text-sm font-bold underline hover:text-yellow-600"
                >
                  已有账号？返回登录
                </button>
              </div>
              {message && (
                <div className={`p-3 mt-4 ${TOKENS.borderThin} ${TOKENS.radius} bg-yellow-100 text-sm font-bold`}>
                  {message}
                </div>
              )}
            </Panel>
          )}
        </div>
      ) : !leaderProfile || leaderProfile.status === 'rejected' ? (
        <div className="max-w-2xl mx-auto mt-8">
          <Panel title="团长申请" headerColor={TOKENS.accentYellow}>
            {leaderProfile?.status === 'rejected' && (
              <div className={`mb-4 p-4 ${TOKENS.borderThick} ${TOKENS.radius} bg-red-100 text-red-800`}>
                <strong>申请已被驳回</strong>
                <p className="mt-2 text-sm">您的团长申请未通过审核，请修改信息后重新提交。</p>
              </div>
            )}
            <BrutInput
              label="团长姓名"
              value={applyForm.name}
              onChange={(v) => setApplyForm({ ...applyForm, name: v })}
              placeholder="请输入您的真实姓名"
            />
            <div className={`mb-4 p-3 ${TOKENS.borderThin} ${TOKENS.radius} bg-blue-50 text-sm`}>
              <strong className="block mb-2">审核说明：</strong>
              <p>提交申请后，管理员会在1-3个工作日内审核。审核通过后您就可以创建拼单活动了！</p>
              <p className="mt-1 text-xs text-gray-500">身份证号和银行账号等信息可后续完善</p>
            </div>
            <BrutButton 
              onClick={async () => {
                if (!applyForm.name) {
                  setMessage('请填写姓名');
                  return;
                }
                setLoading(true);
                try {
                  await leaderApi.apply({
                    name: applyForm.name,
                    id_card: '000000000000000000'  // 默认值
                  }, auth.token);
                  setMessage('已提交申请，请等待管理员审核');
                  await refreshLeaderProfile();
                } catch (err) {
                  setMessage(`申请失败: ${err.message}`);
                } finally {
                  setLoading(false);
                }
              }}
              disabled={loading} 
              className="w-full"
            >
              {loading ? '提交中...' : (leaderProfile?.status === 'rejected' ? '重新提交' : '提交申请')}
            </BrutButton>
            {message && (
              <div className={`mt-4 p-3 ${TOKENS.borderThin} ${TOKENS.radius} bg-yellow-100 text-sm font-bold`}>
                {message}
              </div>
            )}
          </Panel>
        </div>
      ) : leaderProfile.status === 'pending' ? (
        <div className="max-w-2xl mx-auto mt-16 text-center">
          <Panel title="申请审核中" headerColor={TOKENS.accentCyan}>
            <div className="py-8">
              <div className={`inline-block p-4 ${TOKENS.borderThick} ${TOKENS.radius} bg-cyan-100 mb-4`}>
                <Calendar size={48} />
              </div>
              <h3 className="font-black text-2xl mb-2">您的申请正在审核中</h3>
              <p className="text-gray-600 mb-4">管理员将在1-3个工作日内完成审核</p>
              <div className={`p-4 ${TOKENS.borderThin} ${TOKENS.radius} bg-gray-50 text-left`}>
                <div className="grid grid-cols-2 gap-4 text-sm">
                  <div>
                    <span className="text-gray-600">申请人：</span>
                    <strong>{leaderProfile.name}</strong>
                  </div>
                  <div>
                    <span className="text-gray-600">身份证：</span>
                    <strong>{leaderProfile.id_card}</strong>
                  </div>
                  <div className="col-span-2">
                    <span className="text-gray-600">银行账号：</span>
                    <strong>{leaderProfile.bank_account}</strong>
                  </div>
                </div>
              </div>
            </div>
          </Panel>
        </div>
      ) : (
        <div className="grid grid-cols-3 gap-6">
          {/* Stats */}
          <BrutCard>
            <div className="flex items-center gap-4 mb-4">
              <div className={`p-3 ${TOKENS.borderThin} ${TOKENS.radius} bg-yellow-200`}>
                <Package size={24} />
              </div>
              <div>
                <div className="font-black text-3xl font-mono">{myEvents.length}</div>
                <div className="text-sm font-bold uppercase">总活动数</div>
              </div>
            </div>
          </BrutCard>

          <BrutCard>
            <div className="flex items-center gap-4 mb-4">
              <div className={`p-3 ${TOKENS.borderThin} ${TOKENS.radius} bg-cyan-200`}>
                <Users size={24} />
              </div>
              <div>
                <div className="font-black text-3xl font-mono">
                  {myEvents.reduce((sum, e) => sum + e.current_qty, 0)}
                </div>
                <div className="text-sm font-bold uppercase">累计参团</div>
              </div>
            </div>
          </BrutCard>

          <BrutCard>
            <div className="flex items-center gap-4 mb-4">
              <div className={`p-3 ${TOKENS.borderThin} ${TOKENS.radius} bg-green-300`}>
                <Calendar size={24} />
              </div>
              <div>
                <div className="font-black text-3xl font-mono">
                  {myEvents.filter(e => e.status === 'success').length}
                </div>
                <div className="text-sm font-bold uppercase">成团数量</div>
              </div>
            </div>
          </BrutCard>

          {/* Create Event Form */}
          <div className="col-span-2">
            <Panel 
              title={showCreateForm ? "创建拼单活动" : "我的活动"}
              actions={
                !showCreateForm ? (
                  <BrutButton onClick={() => setShowCreateForm(true)} className="py-2 px-4 text-xs">
                    <Plus size={14} className="inline mr-1" />
                    创建活动
                  </BrutButton>
                ) : (
                  <BrutButton variant="secondary" onClick={() => setShowCreateForm(false)} className="py-2 px-4 text-xs">
                    取消
                  </BrutButton>
                )
              }
            >
              {showCreateForm ? (
                <div>
                  {!showCreateProduct ? (
                    <>
                      <ProductSearch
                        onSelect={(product) => {
                          setNewEvent({ 
                            ...newEvent, 
                            product_id: product.id,
                            product_name: product.name 
                          });
                        }}
                        onCreateNew={(productName) => {
                          setNewProduct({ ...newProduct, name: productName });
                          setShowCreateProduct(true);
                        }}
                        auth={auth}
                      />
                      {newEvent.product_name && (
                        <div className="mt-3 mb-4 p-3 bg-green-100 border-2 border-green-600 rounded font-bold">
                          ✓ 已选择: {newEvent.product_name}
                        </div>
                      )}
                    </>
                  ) : (
                    <div className={`mb-4 p-4 ${TOKENS.borderThick} ${TOKENS.radius} bg-green-50`}>
                      <h3 className="font-black uppercase mb-3">新建商品</h3>
                      <BrutInput
                        label="商品名称"
                        value={newProduct.name}
                        onChange={(v) => setNewProduct({ ...newProduct, name: v })}
                      />
                      <div className="grid grid-cols-2 gap-4">
                        <BrutInput
                          label="原价"
                          type="number"
                          value={newProduct.price}
                          onChange={(v) => setNewProduct({ ...newProduct, price: parseFloat(v) || 0 })}
                        />
                        <BrutInput
                          label="拼团价"
                          type="number"
                          value={newProduct.group_price}
                          onChange={(v) => setNewProduct({ ...newProduct, group_price: parseFloat(v) || 0 })}
                        />
                      </div>
                      <BrutInput
                        label="初始库存"
                        type="number"
                        value={newProduct.stock}
                        onChange={(v) => setNewProduct({ ...newProduct, stock: parseInt(v) || 100 })}
                      />
                      <div className="flex gap-2 mt-4">
                        <BrutButton onClick={handleCreateProduct} className="flex-1" disabled={loading}>
                          {loading ? '创建中...' : '确认创建'}
                        </BrutButton>
                        <BrutButton 
                          variant="secondary" 
                          onClick={() => setShowCreateProduct(false)}
                          className="flex-1"
                        >
                          返回
                        </BrutButton>
                      </div>
                    </div>
                  )}
                  {!showCreateProduct && (
                    <div>

                  <BrutInput
                    label="成团人数"
                    type="number"
                    value={newEvent.required_qty}
                    onChange={(val) => setNewEvent({ ...newEvent, required_qty: parseInt(val) || 10 })}
                    placeholder="输入成团所需人数"
                  />

                  <BrutInput
                    label="活动时长 (小时)"
                    type="number"
                    value={newEvent.duration_hours}
                    onChange={(val) => setNewEvent({ ...newEvent, duration_hours: parseInt(val) || 24 })}
                    placeholder="输入活动持续时间"
                  />

                  <BrutButton onClick={handleCreateEvent} disabled={loading} className="w-full">
                    确认创建
                  </BrutButton>

                  {message && (
                    <div className={`mt-4 p-3 ${TOKENS.borderThin} ${TOKENS.radius} bg-yellow-100 text-sm font-bold`}>
                      {message}
                    </div>
                  )}
                    </div>
                  )}
                </div>
              ) : (
                <div className="space-y-4">
                  {myEvents.map(event => {
                    const status = getEventStatus(event);
                    const progress = (event.current_qty / event.required_qty) * 100;
                    const remaining = event.required_qty - event.current_qty;
                    
                    return (
                      <div key={event.id} className={`p-4 ${TOKENS.borderThick} ${TOKENS.radius} ${TOKENS.shadowSm} bg-white hover:shadow-[6px_6px_0_0_#000] transition-all`}>
                        <div className="flex items-start justify-between mb-3">
                          <div className="flex-1">
                            <h3 className="font-black text-lg mb-1">
                              {event.product?.name || '未知商品'}
                            </h3>
                            <div className="text-sm text-gray-600 flex items-center gap-2">
                              <span>ID: {event.id}</span>
                              <span>•</span>
                              <span>创建: {new Date(event.start_at).toLocaleDateString()}</span>
                            </div>
                          </div>
                          <BrutTag color={status.color}>{status.text}</BrutTag>
                        </div>

                        {/* 拼团进度 */}
                        <div className="mb-3">
                          <div className="flex items-center justify-between mb-2">
                            <span className="text-sm font-bold">拼团进度</span>
                            <span className="font-mono text-sm font-black">
                              {event.current_qty}/{event.required_qty} 人
                              {remaining > 0 && (
                                <span className="text-orange-600 ml-2">
                                  还差 {remaining} 人
                                </span>
                              )}
                            </span>
                          </div>
                          <div className={`h-3 ${TOKENS.borderThin} ${TOKENS.radius} bg-white overflow-hidden`}>
                            <div
                              className={`h-full transition-all ${progress >= 100 ? 'bg-green-500' : 'bg-black'}`}
                              style={{ width: `${Math.min(progress, 100)}%` }}
                            />
                          </div>
                        </div>

                        {/* 商品价格 */}
                        <div className="mb-3 flex items-center justify-between">
                          <div>
                            <span className="text-xs text-gray-600">拼团价</span>
                            <span className="text-2xl font-black font-mono ml-2">
                              ¥{event.product?.group_price || 0}
                            </span>
                            <span className="text-sm line-through text-gray-500 ml-2">
                              ¥{event.product?.price || 0}
                            </span>
                          </div>
                          <div className="text-right">
                            <div className="text-xs text-gray-600">预计收益</div>
                            <div className="text-lg font-black text-green-600">
                              ¥{((event.product?.group_price || 0) * event.current_qty * 0.05).toFixed(2)}
                            </div>
                          </div>
                        </div>

                        <div className="mb-3">
                          <div className="flex items-center justify-between mb-2">
                            <span className="text-sm font-bold">进度</span>
                            <span className="font-mono text-sm font-bold">
                              {event.current_qty}/{event.required_qty}
                            </span>
                          </div>
                          <div className={`h-2 ${TOKENS.borderThin} ${TOKENS.radius} bg-white overflow-hidden`}>
                            <div
                              className="h-full bg-black transition-all"
                              style={{ width: `${getProgress(event)}%` }}
                            />
                          </div>
                        </div>

                        {/* 倒计时 */}
                        <div className="flex items-center justify-between text-sm mb-3">
                          <span className="font-mono text-gray-600">
                            截止时间
                          </span>
                          <span className="font-mono font-bold">
                            {new Date(event.end_at).toLocaleString()}
                          </span>
                        </div>

                        {/* 参与人员 */}
                        {event.orders && event.orders.length > 0 && (
                          <div className={`mt-3 p-3 ${TOKENS.borderThin} ${TOKENS.radius} bg-gray-50`}>
                            <div className="font-bold text-sm mb-2">
                              参与人员 ({event.orders.length}人)
                            </div>
                            <div className="space-y-1 max-h-32 overflow-y-auto">
                              {event.orders.map((order, idx) => (
                                <div key={order.id} className="flex items-center justify-between text-xs">
                                  <span className="flex items-center gap-2">
                                    <span className="font-mono text-gray-500">#{idx + 1}</span>
                                    <span>用户ID: {order.user_id}</span>
                                  </span>
                                  <span className="flex items-center gap-2">
                                    <span className="font-mono">¥{order.total_amount}</span>
                                    <span className={`px-2 py-0.5 rounded ${
                                      order.status === '已成团' ? 'bg-green-200 text-green-800' :
                                      order.status === '已取消' ? 'bg-gray-200 text-gray-600' :
                                      'bg-yellow-200 text-yellow-800'
                                    }`}>
                                      {order.status}
                                    </span>
                                  </span>
                                </div>
                              ))}
                            </div>
                          </div>
                        )}

                        {/* 刷新按钮 */}
                        <div className="mt-3">
                          <BrutButton
                            variant="secondary"
                            onClick={() => loadMyEvents()}
                            className="w-full py-2 text-xs"
                          >
                            🔄 刷新数据
                          </BrutButton>
                        </div>
                      </div>
                    );
                  })}
                  {myEvents.length === 0 && (
                    <div className="text-center py-8 text-gray-500">
                      暂无活动，点击右上角创建
                    </div>
                  )}
                </div>
              )}
            </Panel>
          </div>

          {/* Available Products */}
          <div className="col-span-1">
            <Panel title="可用商品" headerColor={TOKENS.accentGreen}>
              <div className="space-y-3 max-h-[600px] overflow-y-auto">
                {products.map(product => (
                  <div key={product.id} className={`p-3 ${TOKENS.borderThin} ${TOKENS.radius}`}>
                    <div className="font-bold text-sm mb-1">{product.name}</div>
                    <div className="flex items-center justify-between">
                      <span className="font-mono text-lg font-black">
                        ¥{product.group_price}
                      </span>
                      <span className="text-xs text-gray-600">
                        库存: {product.inventory?.stock_qty || 0}
                      </span>
                    </div>
                  </div>
                ))}
                {products.length === 0 && (
                  <div className="text-center py-4 text-gray-500 text-sm">
                    暂无可用商品
                  </div>
                )}
              </div>
            </Panel>
          </div>
        </div>
      )}
    </div>
  );
}
